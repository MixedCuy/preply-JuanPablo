import axios from 'axios'
export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1', timeout: 20_000 })
export type Bar = { timestamp:string; open:number; high:number; low:number; close:number; volume:number; vwap?:number|null; sma20?:number|null; ema20?:number|null; rsi14?:number|null; bb_upper?:number|null; bb_lower?:number|null }
export type Market = { symbol:string; asset_type:string; currency:string; source:string; feed:string|null; updated_at:string; bars:Bar[] }
export const market = async (symbol:string, assetType='stock', days=180) => (await api.get<Market>(`/market/${encodeURIComponent(symbol)}`, {params:{asset_type:assetType,days}})).data
export const indicators = async (symbol:string, assetType='stock', days=180, timeframe='1Day') => (await api.get<Market>(`/indicators/${encodeURIComponent(symbol)}`, {params:{asset_type:assetType,days,timeframe}})).data
