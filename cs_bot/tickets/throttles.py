from rest_framework.throttling import SimpleRateThrottle

class IngestApiKeyThrottle(SimpleRateThrottle):
    scope = 'ingest'
    def get_cache_key(self, request, view):
        api_key = request.headers.get("X-API-Key") or request.query_params.get("api_key")
        if not api_key:
            return self.cache_format % {'scope': f'{self.scope}:anon', 'ident': self.get_ident(request)}
        return self.cache_format % {'scope': f'{self.scope}:{api_key}', 'ident': ''}
