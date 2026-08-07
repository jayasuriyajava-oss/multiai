(function (window) {
  'use strict';

  var _apiKey = '';
  var _websiteId = '';
  var _endpoint = 'http://127.0.0.1:8000/ci/events';
  var _sessionId = 'SES_' + Math.random().toString(36).substring(2, 10).toUpperCase();

  var EnterpriseTracker = {
    init: function (config) {
      if (!config || !config.apiKey) {
        console.error('[EnterpriseTracker] apiKey is required in init()');
        return;
      }
      _apiKey = config.apiKey;
      _websiteId = config.websiteId || '';
      if (config.endpoint) _endpoint = config.endpoint;
      console.log('[EnterpriseTracker] Initialized session:', _sessionId);
    },

    track: function (eventType, payload) {
      if (!_apiKey) {
        console.warn('[EnterpriseTracker] Cannot track event: not initialized. Call EnterpriseTracker.init() first.');
        return;
      }

      var body = {
        event_type: eventType,
        session_id: _sessionId,
        customer_id: (payload && payload.customer_id) || null,
        product_id: (payload && payload.product_id) || null,
        page_url: (payload && payload.page_url) || window.location.pathname,
        timestamp: new Date().toISOString(),
        metadata: payload || {}
      };

      fetch(_endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-API-Key': _apiKey
        },
        body: JSON.stringify(body)
      }).catch(function (err) {
        console.error('[EnterpriseTracker] Failed to send event:', err);
      });
    }
  };

  window.EnterpriseTracker = EnterpriseTracker;
})(window);
