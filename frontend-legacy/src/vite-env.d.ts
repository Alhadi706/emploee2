/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_URL: string
  readonly VITE_AUTH_ENABLED?: string
  readonly VITE_MAP_CENTER_LAT?: string
  readonly VITE_MAP_CENTER_LNG?: string
  readonly VITE_MAP_ZOOM?: string
  readonly VITE_MAP_TILE_URL?: string
  readonly VITE_ENABLE_DEMO_MODE?: string
  readonly VITE_ENABLE_ANALYTICS?: string
  readonly VITE_QUERY_STALE_TIME?: string
  readonly VITE_QUERY_CACHE_TIME?: string
}

interface ImportMeta {
  readonly env: ImportMetaEnv
}
