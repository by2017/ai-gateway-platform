import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1/admin',
  timeout: 30000,
})

// AIGC START
const proxyApi = axios.create({
  baseURL: '/v1',
  timeout: 60000,
})
// AIGC END

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('admin_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// AIGC START
export type MonitoringStatsParams = {
  window_minutes?: number
  trend_points?: number
}

export type SystemSettingsPayload = {
  app_name?: string
  default_rate_limit?: number
  default_quota?: number
  cost_alert_threshold?: number
  audit_log_retention_days?: number
  allowed_origins?: string[]
  maintenance_mode?: boolean
}

export type ProxyRequestOptions = {
  apiKey: string
}

export type UpstreamAccountPayload = {
  name: string
  user_id: string
  provider: string
  api_type: string
  base_url: string
  api_key?: string
  supported_models: string[]
  priority: number
  enabled: boolean
  balance_status?: string
}

export type UpstreamAccountQuery = {
  user_id?: string
  api_type?: string
  balance_status?: string
}
// AIGC END

// ── 模型管理 ──
export const getModels = () => api.get('/models')
export const createModel = (data: any) => api.post('/models', data)
export const updateModel = (id: string, data: any) => api.put(`/models/${id}`, data)
export const deleteModel = (id: string) => api.delete(`/models/${id}`)

// ── API Key 管理 ──
export const getKeys = () => api.get('/keys')
export const createKey = (data: any) => api.post('/keys', data)
// AIGC START
export const updateKey = (id: string, data: any) => api.put(`/keys/${id}`, data)
// AIGC END
export const deleteKey = (id: string) => api.delete(`/keys/${id}`)

// AIGC START
// ── 上游账号池管理 ──
export const getUpstreamAccounts = (params?: UpstreamAccountQuery) => api.get('/upstream-accounts', { params })
export const createUpstreamAccount = (data: UpstreamAccountPayload) => api.post('/upstream-accounts', data)
export const updateUpstreamAccount = (id: string, data: Partial<UpstreamAccountPayload>) =>
  api.put(`/upstream-accounts/${id}`, data)
export const deleteUpstreamAccount = (id: string) => api.delete(`/upstream-accounts/${id}`)
export const resetUpstreamAccountBalance = (id: string) => api.post(`/upstream-accounts/${id}/reset-balance`)
export const resetExhaustedUpstreamAccounts = (params?: UpstreamAccountQuery) =>
  api.post('/upstream-accounts/reset-exhausted', null, { params })
// AIGC END

// ── 路由管理 ──
export const getRoutes = () => api.get('/routes')
export const createRoute = (data: any) => api.post('/routes', data)
export const updateRoute = (id: string, data: any) => api.put(`/routes/${id}`, data)
export const deleteRoute = (id: string) => api.delete(`/routes/${id}`)

// ── 用量统计 ──
export const getUsage = () => api.get('/usage')
export const getDailyUsage = () => api.get('/usage/daily')
export const getUsageByModel = () => api.get('/usage/by-model')

// ── 审计日志 ──
export const getAuditLogs = (params?: any) => api.get('/audit-logs', { params })

// ── 健康检查 ──
export const getHealth = () => api.get('/monitoring/health')
// AIGC START
export const getMonitoringStats = (params?: MonitoringStatsParams) => api.get('/monitoring/stats', { params })
export const getSystemSettings = () => api.get('/settings')
export const updateSystemSettings = (data: SystemSettingsPayload) => api.put('/settings', data)
// AIGC END

// ── 登录 ──
export const adminLogin = (data: any) => api.post('/login', data)

// AIGC START
const withProxyHeaders = (options: ProxyRequestOptions) => ({
  headers: {
    Authorization: `Bearer ${options.apiKey}`,
  },
})

export const proxyChatCompletions = (data: any, options: ProxyRequestOptions) =>
  proxyApi.post('/chat/completions', data, withProxyHeaders(options))

export const proxyCompletions = (data: any, options: ProxyRequestOptions) =>
  proxyApi.post('/completions', data, withProxyHeaders(options))

export const proxyEmbeddings = (data: any, options: ProxyRequestOptions) =>
  proxyApi.post('/embeddings', data, withProxyHeaders(options))

export const proxyImageGenerations = (data: any, options: ProxyRequestOptions) =>
  proxyApi.post('/images/generations', data, withProxyHeaders(options))

export const proxyModels = (options: ProxyRequestOptions) => proxyApi.get('/models', withProxyHeaders(options))
// AIGC END

export default api
