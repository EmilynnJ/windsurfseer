from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
import uuid

User = get_user_model()


class Product(models.Model):
    PRODUCT_TYPES = [
        ('digital', 'Digital'),
        ('physical', 'Physical'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('out_of_stock', 'Out of Stock'),
        ('draft', 'Draft'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reader = models.ForeignKey(User, on_delete=models.CASCADE, related_name='products', limit_choices_to={'role': 'reader'})
    
    # Basic info
    name = models.CharField(max_length=200)
    description = models.TextField()
    product_type = models.CharField(max_length=10, choices=PRODUCT_TYPES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    
    # Pricing
    price = models.DecimalField(max_digits=8, decimal_places=2)
    sale_price = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    
    # Inventory (for physical products)
    inventory_count = models.PositiveIntegerField(default=0)
    track_inventory = models.BooleanField(default=True)
    
    # Digital product specific
    digital_file = models.FileField(upload_to='digital_products/', null=True, blank=True)
    file_size = models.PositiveIntegerField(null=True, blank=True)
    download_limit = models.PositiveIntegerField(default=5)
    download_expiry_days = models.PositiveIntegerField(default=30)
    
    # Images
    main_image = models.ImageField(upload_to='product_images/', null=True, blank=True)
    additional_images = models.JSONField(default=list, help_text="List of image URLs")
    
    # Categories and tags
    category = models.CharField(max_length=100)
    tags = models.JSONField(default=list, help_text="List of tags")
    
    # Stripe integration
    stripe_product_id = models.CharField(max_length=100, blank=True)
    stripe_price_id = models.CharField(max_length=100, blank=True)
    
    # SEO and metadata
    slug = models.SlugField(max_length=200, unique=True)
    meta_title = models.CharField(max_length=200, blank=True)
    meta_description = models.TextField(max_length=500, blank=True)
    
    # Stats
    view_count = models.PositiveIntegerField(default=0)
    order_count = models.PositiveIntegerField(default=0)
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    review_count = models.PositiveIntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'marketplace_product'
        verbose_name = 'Product'
        verbose_name_plural = 'Products'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['reader', 'status']),
            models.Index(fields=['product_type', 'status']),
            models.Index(fields=['category']),
            models.Index(fields=['price']),
        ]
    
    def __str__(self):
        return f"{self.name} by {self.reader.email}"
    
    @property
    def current_price(self):
        return self.sale_price if self.sale_price else self.price
    
    @property
    def is_on_sale(self):
        return self.sale_price is not None and self.sale_price < self.price
    
    @property
    def is_digital(self):
        return self.product_type == 'digital'
    
    @property
    def is_physical(self):
        return self.product_type == 'physical'
    
    @property
    def is_in_stock(self):
        if self.is_digital:
            return True
        return not self.track_inventory or self.inventory_count > 0


class Order(models.Model):
    ORDER_STATUS = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('processing', 'Processing'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered'),
        ('cancelled', 'Cancelled'),
        ('refunded', 'Refunded'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_number = models.CharField(max_length=20, unique=True, db_index=True)
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    
    # Payment
    status = models.CharField(max_length=20, choices=ORDER_STATUS, default='pending')
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    tax_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    shipping_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    
    # Stripe integration
    stripe_payment_intent_id = models.CharField(max_length=100, blank=True)
    stripe_charge_id = models.CharField(max_length=100, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Shipping (for physical products)
    shipping_name = models.CharField(max_length=100, blank=True)
    shipping_address = models.JSONField(default=dict, blank=True)
    tracking_number = models.CharField(max_length=100, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    
    # Notes
    client_notes = models.TextField(blank=True)
    admin_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'marketplace_order'
        verbose_name = 'Order'
        verbose_name_plural = 'Orders'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['client', 'status']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Order {self.order_number} - {self.client.email}"
    
    @property
    def has_physical_items(self):
        return self.items.filter(product__product_type='physical').exists()
    
    @property
    def has_digital_items(self):
        return self.items.filter(product__product_type='digital').exists()


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='order_items')
    
    # Product snapshot (to preserve current state)
    product_name = models.CharField(max_length=200)
    product_price = models.DecimalField(max_digits=8, decimal_places=2)
    product_image = models.URLField(blank=True)
    
    quantity = models.PositiveIntegerField(default=1)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'marketplace_order_item'
        verbose_name = 'Order Item'
        verbose_name_plural = 'Order Items'
        unique_together = ['order', 'product']
    
    def __str__(self):
        return f"{self.product_name} x {self.quantity}"


class DigitalDownload(models.Model):
    order_item = models.OneToOneField(OrderItem, on_delete=models.CASCADE, related_name='digital_download')
    download_url = models.URLField()
    download_token = models.CharField(max_length=100, unique=True, db_index=True)
    
    # Usage tracking
    download_count = models.PositiveIntegerField(default=0)
    max_downloads = models.PositiveIntegerField(default=5)
    
    # Expiry
    expires_at = models.DateTimeField()
    last_downloaded_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'marketplace_digital_download'
        verbose_name = 'Digital Download'
        verbose_name_plural = 'Digital Downloads'
        indexes = [
            models.Index(fields=['download_token']),
            models.Index(fields=['expires_at']),
        ]
    
    def __str__(self):
        return f"Download for {self.order_item.product_name}"
    
    @property
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    @property
    def can_download(self):
        return not self.is_expired and self.download_count < self.max_downloads
    
    def increment_download_count(self):
        self.download_count += 1
        self.last_downloaded_at = timezone.now()
        self.save(update_fields=['download_count', 'last_downloaded_at'])


class ProductReview(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='product_reviews')
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='reviews')
    
    rating = models.IntegerField(choices=[(i, i) for i in range(1, 6)])
    title = models.CharField(max_length=200, blank=True)
    comment = models.TextField(max_length=1000, blank=True)
    
    # Verification
    verified_purchase = models.BooleanField(default=True)
    is_public = models.BooleanField(default=True)
    
    # Admin moderation
    is_approved = models.BooleanField(default=True)
    admin_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'marketplace_product_review'
        unique_together = ['product', 'client', 'order']
        verbose_name = 'Product Review'
        verbose_name_plural = 'Product Reviews'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.client.email} - {self.product.name} - {self.rating} stars"


class Coupon(models.Model):
    DISCOUNT_TYPES = [
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount'),
    ]
    
    code = models.CharField(max_length=50, unique=True, db_index=True)
    description = models.TextField(blank=True)
    
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPES)
    discount_value = models.DecimalField(max_digits=8, decimal_places=2)
    
    # Usage limits
    usage_limit = models.PositiveIntegerField(null=True, blank=True)
    usage_count = models.PositiveIntegerField(default=0)
    per_customer_limit = models.PositiveIntegerField(default=1)
    
    # Validity
    starts_at = models.DateTimeField()
    expires_at = models.DateTimeField()
    is_active = models.BooleanField(default=True)
    
    # Restrictions
    minimum_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    applicable_products = models.ManyToManyField(Product, blank=True, related_name='coupons')
    applicable_readers = models.ManyToManyField(User, blank=True, related_name='coupons', limit_choices_to={'role': 'reader'})
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'marketplace_coupon'
        verbose_name = 'Coupon'
        verbose_name_plural = 'Coupons'
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['is_active', 'starts_at', 'expires_at']),
        ]
    
    def __str__(self):
        return f"{self.code} - {self.discount_value}{'%' if self.discount_type == 'percentage' else ''}"
    
    @property
    def is_valid(self):
        now = timezone.now()
        return (self.is_active and 
                self.starts_at <= now <= self.expires_at and
                (self.usage_limit is None or self.usage_count < self.usage_limit))
    
    def calculate_discount(self, cart_total):
        if not self.is_valid or cart_total < self.minimum_amount:
            return 0
        
        if self.discount_type == 'percentage':
            return cart_total * (self.discount_value / 100)
        else:
            return min(self.discount_value, cart_total)
