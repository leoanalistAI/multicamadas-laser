export interface Params {
  camadas: number
  largura: number
  espessura: number
  moldura: number
  min_detalhe: number
  ilha_min: number
  ponte: number
  pontes: boolean
  inverter: boolean
  modo: 'tom' | 'ia'
  mistura: number
  detectar_fundo: boolean
}

export type Ponto = [number, number]
export interface Poligono { e: Ponto[]; f: Ponto[][] }

export interface ResumoCamada {
  indice: number
  pecas: number
  avulsas: number
  pontes: number
  removidas: number
  perdido: number
  alerta: boolean
  corte_mm: number
}

export interface Camada extends ResumoCamada {
  mascara: string
  poligonos: Poligono[]
  marcacao: Poligono[]
  cor_imagem: string
  cor_madeira: string
}

export interface Indicadores {
  largura_mm: number
  altura_mm: number
  profundidade_mm: number
  pecas: number
  avulsas: number
  removidas: number
  corte_m: number
  fundo_liso: boolean
  px_mm: number
}

export interface Preview {
  camadas: Camada[]
  indicadores: Indicadores
  px: [number, number]
  px_fonte: [number, number]
  recorte_fundo: boolean
  tempo_ms: number
}

export interface Preset { id: string; nome: string; descricao: string; valores: Partial<Params> }
export interface Config { presets: Preset[]; padrao: Params; limites: Record<string, [number, number]> }
export interface Saude { ia: 'carregando' | 'pronto' | 'indisponivel'; motivo: string }
export interface ImagemInfo { id: string; largura: number; altura: number }
export interface Job {
  id: string
  estado: 'rodando' | 'pronto' | 'erro'
  progresso: number
  etapa: string
  erro: string | null
  resumo: { camadas: ResumoCamada[]; indicadores: Indicadores } | null
}
export interface Pedido {
  imagem_id: string
  crop: number[] | null
  params: Params
  cores?: string[]
  nome?: string
}

async function json<T>(r: Response): Promise<T> {
  if (!r.ok) {
    let msg = `Erro ${r.status}`
    try {
      const j = await r.json()
      msg = j.erro ?? (typeof j.detail === 'string' ? j.detail : msg)
    } catch { /* resposta sem JSON */ }
    throw new Error(msg)
  }
  return r.json()
}

const post = (url: string, corpo: unknown, signal?: AbortSignal) =>
  fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo), signal })

export const api = {
  saude: () => fetch('/api/saude').then(json<Saude>),
  config: () => fetch('/api/presets').then(json<Config>),
  enviarImagem: (arquivo: File) => {
    const f = new FormData()
    f.append('arquivo', arquivo)
    return fetch('/api/imagem', { method: 'POST', body: f }).then(json<ImagemInfo>)
  },
  preview: (p: Pedido, signal: AbortSignal) => post('/api/preview', p, signal).then(json<Preview>),
  exportar: (p: Pedido) => post('/api/exportar', p).then(json<{ id: string }>),
  job: (id: string) => fetch(`/api/exportar/${id}`).then(json<Job>),
  urlZip: (id: string) => `/api/exportar/${id}/zip`,
}
