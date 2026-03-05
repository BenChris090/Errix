import re
from django.utils import timezone
from django.db import transaction
from .models import PageView, UserSession, VisitorAnalytics, ProductAnalytics, CustomerBehavior, CustomerJourney
from datetime import date, datetime


class AnalyticsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        
    def __call__(self, request):
        # Track page views for non-admin pages
        if not request.path.startswith('/custom-admin/') and not request.path.startswith('/admin/'):
            self.track_page_view(request)
        
        response = self.get_response(request)
        return response
    
    def track_page_view(self, request):
        try:
            # Get visitor information
            visitor_ip = self.get_client_ip(request)
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            referrer = request.META.get('HTTP_REFERER', '')
            session_id = request.session.session_key or 'anonymous'
            
            # Detect mobile and bot
            is_mobile = self.is_mobile_device(user_agent)
            is_bot = self.is_bot(user_agent)
            
            # Create page view record
            page_view = PageView.objects.create(
                page=request.path,
                visitor_ip=visitor_ip,
                user_agent=user_agent,
                session_id=session_id,
                referrer=referrer,
                is_mobile=is_mobile,
                is_bot=is_bot
            )
            
            # Update or create user session
            self.update_user_session(session_id, visitor_ip, user_agent, is_mobile)
            
            # Update daily analytics
            self.update_daily_analytics(is_mobile, is_bot)
            
            # Track customer behavior
            self.track_customer_behavior(request, session_id, is_mobile)
            
            # Track customer journey
            self.track_customer_journey(request, session_id)
            
            # Track product views if on product page
            if '/shop.html' in request.path or '/products.html' in request.path:
                self.track_product_view(request)
                
        except Exception as e:
            # Log error but don't break the request
            print(f"Analytics tracking error: {e}")
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
    
    def is_mobile_device(self, user_agent):
        mobile_patterns = [
            r'Mobile', r'Android', r'iPhone', r'iPad', r'Windows Phone',
            r'BlackBerry', r'Opera Mini', r'IEMobile'
        ]
        return any(re.search(pattern, user_agent, re.IGNORECASE) for pattern in mobile_patterns)
    
    def is_bot(self, user_agent):
        bot_patterns = [
            r'bot', r'spider', r'crawler', r'scraper', r'Googlebot',
            r'Bingbot', r'Slurp', r'DuckDuckBot', r'Baiduspider'
        ]
        return any(re.search(pattern, user_agent, re.IGNORECASE) for pattern in bot_patterns)
    
    def update_user_session(self, session_id, visitor_ip, user_agent, is_mobile):
        try:
            session, created = UserSession.objects.get_or_create(
                session_id=session_id,
                defaults={
                    'visitor_ip': visitor_ip,
                    'user_agent': user_agent,
                    'is_mobile': is_mobile
                }
            )
            
            if not created:
                session.page_views += 1
                session.last_activity = timezone.now()
                session.save()
            else:
                session.page_views = 1
                session.save()
                
        except Exception as e:
            print(f"Session update error: {e}")
    
    def update_daily_analytics(self, is_mobile, is_bot):
        try:
            today = date.today()
            
            analytics, created = VisitorAnalytics.objects.get_or_create(
                date=today,
                defaults={
                    'total_visitors': 1,
                    'unique_visitors': 1,
                    'page_views': 1,
                    'mobile_visitors': 1 if is_mobile else 0,
                    'desktop_visitors': 0 if is_mobile else 1,
                    'bot_visits': 1 if is_bot else 0
                }
            )
            
            if not created:
                analytics.page_views += 1
                if is_mobile:
                    analytics.mobile_visitors += 1
                else:
                    analytics.desktop_visitors += 1
                if is_bot:
                    analytics.bot_visits += 1
                analytics.save()
                
        except Exception as e:
            print(f"Daily analytics update error: {e}")
    
    def track_product_view(self, request):
        try:
            # This will be enhanced when we have product detail pages
            # For now, just track general shop page views
            pass
        except Exception as e:
            print(f"Product view tracking error: {e}")
    
    def track_customer_behavior(self, request, session_id, is_mobile):
        """Track detailed customer behavior patterns"""
        try:
            today = date.today()
            now = datetime.now()
            
            # Determine device type
            device_type = 'mobile' if is_mobile else 'desktop'
            
            # Determine visit time and day
            hour = now.hour
            if 6 <= hour < 12:
                visit_time = 'morning'
            elif 12 <= hour < 18:
                visit_time = 'afternoon'
            elif 18 <= hour < 24:
                visit_time = 'evening'
            else:
                visit_time = 'night'
            
            visit_day = now.strftime('%A').lower()
            
            # Get or create behavior record
            behavior, created = CustomerBehavior.objects.get_or_create(
                session_id=session_id,
                date=today,
                defaults={
                    'device_type': device_type,
                    'visit_time': now.time(),
                    'visit_day': visit_day,
                    'pages_visited': 1,
                    'bounce_rate': True  # Will be updated if they visit more pages
                }
            )
            
            if not created:
                behavior.pages_visited += 1
                behavior.bounce_rate = False  # They visited more than 1 page
                behavior.save()
                
        except Exception as e:
            print(f"Customer behavior tracking error: {e}")
    
    def track_customer_journey(self, request, session_id):
        """Track customer journey through the website"""
        try:
            # Get or create journey record
            journey, created = CustomerJourney.objects.get_or_create(
                session_id=session_id,
                defaults={
                    'current_stage': 'landing',
                    'total_pages': 1
                }
            )
            
            if not created:
                journey.total_pages += 1
                journey.save()
            
            # Determine current stage based on URL
            path = request.path
            if '/shop.html' in path or '/products.html' in path:
                stage = 'browsing'
            elif '/cart.html' in path:
                stage = 'cart'
            elif '/checkout.html' in path:
                stage = 'checkout'
            elif '/order-confirmation/' in path:
                stage = 'purchase'
            else:
                stage = 'landing'
            
            # Update journey stage
            if journey.current_stage != stage:
                journey.current_stage = stage
                journey.complete_stage(stage)
                journey.save()
                
        except Exception as e:
            print(f"Customer journey tracking error: {e}")


class SessionTrackingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        
    def __call__(self, request):
        # Ensure session is created
        if not request.session.session_key:
            request.session.create()
        
        response = self.get_response(request)
        return response
