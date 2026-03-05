from django import forms
from .models import Product, Customer, Order, Campaign, RecentImpact
from django.core.validators import MinValueValidator
from django.utils import timezone

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'

class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = '__all__'

class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = '__all__'

class CampaignForm(forms.ModelForm):
    class Meta:
        model = Campaign
        fields = '__all__'

class RecentImpactForm(forms.ModelForm):
    """Enhanced form for Recent Impact with better UI/UX"""
    
    # Enhanced field widgets with better styling
    title = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter a compelling title for your impact...',
            'autocomplete': 'off'
        }),
        help_text='Create an engaging title that captures the essence of your achievement'
    )
    
    description = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Describe the impact, results, and significance of this achievement...',
            'style': 'resize: vertical;'
        }),
        help_text='Provide a detailed description of the impact and its outcomes'
    )
    
    category = forms.ChoiceField(
        choices=RecentImpact._meta.get_field('category').choices,
        widget=forms.Select(attrs={
            'class': 'form-select form-select-lg',
            'id': 'impact-category'
        }),
        help_text='Select the category that best represents this impact'
    )
    
    impact_date = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'max': timezone.now().date().isoformat()
        }),
        help_text='When did this impact occur?'
    )
    
    client_name = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Client or organization name (optional)',
            'autocomplete': 'off'
        }),
        help_text='Name of the client or organization that benefited (if applicable)'
    )
    
    project_value = forms.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': '0.00',
            'step': '0.01',
            'min': '0'
        }),
        help_text='Monetary value or budget of the project (if applicable)'
    )
    
    is_featured = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
            'id': 'featured-checkbox'
        }),
        help_text='Feature this impact on your main showcase'
    )
    
    # Custom metrics field with dynamic input
    metrics_json = forms.CharField(
        required=False,
        widget=forms.HiddenInput(),
        help_text='Additional metrics and KPIs'
    )
    
    class Meta:
        model = RecentImpact
        fields = ['title', 'description', 'image', 'category', 'impact_date', 
                 'client_name', 'project_value', 'is_featured']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            # Pre-populate metrics for editing
            if self.instance.metrics:
                self.fields['metrics_json'].initial = str(self.instance.metrics)
    
    def clean_impact_date(self):
        date = self.cleaned_data['impact_date']
        if date > timezone.now().date():
            raise forms.ValidationError("Impact date cannot be in the future.")
        return date
    
    def clean_project_value(self):
        value = self.cleaned_data['project_value']
        if value is not None and value < 0:
            raise forms.ValidationError("Project value cannot be negative.")
        return value
