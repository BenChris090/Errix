// Website Visitor Tracking Script
// Add this to your main website pages to track visitor activity

(function() {
  'use strict';
  
  // Generate unique visitor ID
  function generateVisitorId() {
    return 'visitor_' + Math.random().toString(36).substr(2, 9) + '_' + Date.now();
  }
  
  // Get or create visitor ID
  function getVisitorId() {
    let visitorId = localStorage.getItem('errix_visitor_id');
    if (!visitorId) {
      visitorId = generateVisitorId();
      localStorage.setItem('errix_visitor_id', visitorId);
    }
    return visitorId;
  }
  
  // Track page view
  function trackPageView() {
    const visitorId = getVisitorId();
    const page = window.location.pathname;
    
    fetch('/api/analytics/track', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        page: page,
        action: 'page_view',
        visitorId: visitorId,
        timestamp: new Date().toISOString()
      })
    }).catch(error => {
      console.log('Analytics tracking failed:', error);
    });
  }
  
  // Track user interactions
  function trackInteraction(action, details = {}) {
    const visitorId = getVisitorId();
    const page = window.location.pathname;
    
    fetch('/api/analytics/track', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        page: page,
        action: action,
        visitorId: visitorId,
        timestamp: new Date().toISOString(),
        details: details
      })
    }).catch(error => {
      console.log('Analytics tracking failed:', error);
    });
  }
  
  // Track add to cart
  function trackAddToCart(productName, productPrice) {
    trackInteraction('add_to_cart', {
      product: productName,
      price: productPrice
    });
  }
  
  // Track checkout start
  function trackCheckoutStart() {
    trackInteraction('checkout_start');
  }
  
  // Track form submissions
  function trackFormSubmission(formType) {
    trackInteraction('form_submit', {
      form: formType
    });
  }
  
  // Track button clicks
  function trackButtonClick(buttonText, buttonLocation) {
    trackInteraction('button_click', {
      button: buttonText,
      location: buttonLocation
    });
  }
  
  // Track image performance
  function trackImagePerformance() {
    const images = document.querySelectorAll('img[loading="lazy"]');
    
    images.forEach(img => {
      const startTime = performance.now();
      
      img.addEventListener('load', () => {
        const loadTime = performance.now() - startTime;
        trackInteraction('image_load', {
          src: img.src,
          loadTime: Math.round(loadTime),
          size: img.naturalWidth + 'x' + img.naturalHeight
        });
      });
      
      img.addEventListener('error', () => {
        trackInteraction('image_error', {
          src: img.src,
          fallback: img.src.includes('unsplash') ? 'unsplash_fallback' : 'placeholder_fallback'
        });
      });
    });
  }

  // Initialize tracking
  function initializeTracking() {
    // Track initial page view
    trackPageView();
    
    // Track image performance
    trackImagePerformance();
    
    // Track add to cart events
    document.addEventListener('click', function(e) {
      if (e.target.matches('[data-track="add-to-cart"]')) {
        const productName = e.target.getAttribute('data-product-name');
        const productPrice = e.target.getAttribute('data-product-price');
        trackAddToCart(productName, productPrice);
      }
    });
    
    // Track checkout events
    document.addEventListener('click', function(e) {
      if (e.target.matches('[data-track="checkout"]')) {
        trackCheckoutStart();
      }
    });
    
    // Track form submissions
    document.addEventListener('submit', function(e) {
      if (e.target.matches('form')) {
        const formType = e.target.getAttribute('data-form-type') || 'contact';
        trackFormSubmission(formType);
      }
    });
    
    // Track important button clicks
    document.addEventListener('click', function(e) {
      if (e.target.matches('[data-track="button"]')) {
        const buttonText = e.target.textContent.trim();
        const buttonLocation = e.target.getAttribute('data-location') || 'unknown';
        trackButtonClick(buttonText, buttonLocation);
      }
    });
  }
  
  // Start tracking when DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeTracking);
  } else {
    initializeTracking();
  }
  
  // Expose tracking functions globally
  window.ErrixAnalytics = {
    trackPageView,
    trackInteraction,
    trackAddToCart,
    trackCheckoutStart,
    trackFormSubmission,
    trackButtonClick
  };
  
})();
