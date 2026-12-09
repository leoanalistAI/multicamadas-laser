import { create } from 'zustand'
import { useMemo } from 'react'
import { api, type Config, type Job, type Params, type Preview, type Saude } from './api'

export interface Imagem {
  id: string
  nome: string
  largura: number
  altura: number
  url: string
  arquivo: File
}

export type Aba = 'montado' | '3d' | 'camadas'
export type Paleta = 'imagem' | 'madeira'

interface Estado {
  config: Config | null
  saude: Saude | null
  imagem: Imagem | null
  enviando: boolean
  crop: number[] | null
  recortando: boolean
  params: Params
  preview: Preview | null
  calculando: boolean
  erro: string | null
  job: Job | null
  aba: Aba
  visiveis: Record<number, boolean>
  coresManuais: Record<number, string>
  paleta: Paleta
  camadaAberta: number | null
  explodir: number

  definir: (parcial: Partial<Pick<Estado, 'aba' | 'paleta' | 'camadaAberta' | 'explodir'>>) => void
  alternarVisivel: (i: number) => void
  mostrarTodas: () => void
  pintar: (i: number, cor: string) => void
  limparCores: () => void
  iniciar: () => Promise<void>
  carregarImagem: (arquivo: File) => Promise<void>
  fecharImagem: () => void
  abrirRecorte: () => void
  aplicarRecorte: (crop: number[] | null) => void
  ajustar: (parcial: Partial<Params>) => void
  aplicarPreset: (id: string) => void
  exportar: () => Promise<void>
  fecharJob: () => void
}

const PADRAO: Params = {
  camadas: 6, largura: 200, espessura: 3, moldura: 10, min_detalhe: 1.5, ilha_min: 25,
  ponte: 2, pontes: false, inverter: false, modo: 'tom', mistura: 0.7, detectar_fundo: true,
}

export const nomeBase = (nome: string) => nome.replace(/\.[^.]+$/, '')

export const useApp = create<Estado>((set, get) => ({
  config: null,
  saude: null,
  imagem: null,
  enviando: false,
  crop: null,
  recortando: false,
  params: PADRAO,
  preview: null,
  calculando: false,
  erro: null,
  job: null,
  aba: 'montado',
  visiveis: {},
  coresManuais: {},
  paleta: 'imagem',
  camadaAberta: null,
  explodir: 0,

  definir: (parcial) => set(parcial),
  alternarVisivel: (i) => set((s) => ({ visiveis: { ...s.visiveis, [i]: !(s.visiveis[i] ?? true) } })),
  mostrarTodas: () => set({ visiveis: {} }),
  pintar: (i, cor) => set((s) => ({ coresManuais: { ...s.coresManuais, [i]: cor } })),
  limparCores: () => set({ coresManuais: {} }),

  iniciar: async () => {
    try {
      const config = await api.config()
      set({ config, params: { ...config.padrao } })
    } catch {
      set({ erro: 'Não consegui falar com o servidor local. Ele está rodando?' })
    }
    const sondar = async () => {
      try {
        const saude = await api.saude()
        set({ saude })
        if (saude.ia === 'carregando') setTimeout(sondar, 1500)
      } catch {
        setTimeout(sondar, 3000)
      }
    }
    sondar()
  },

  carregarImagem: async (arquivo) => {
    set({ enviando: true, erro: null })
    try {
      const info = await api.enviarImagem(arquivo)
      const antiga = get().imagem
      if (antiga) URL.revokeObjectURL(antiga.url)
      set({
        imagem: { ...info, nome: arquivo.name, url: URL.createObjectURL(arquivo), arquivo },
        preview: null,
        crop: null,
        visiveis: {},
        coresManuais: {},
        camadaAberta: null,
        recortando: true, // toda imagem nova passa pelo recorte antes de processar
      })
    } catch (e) {
      set({ erro: (e as Error).message })
    } finally {
      set({ enviando: false })
    }
  },

  fecharImagem: () => {
    const im = get().imagem
    if (im) URL.revokeObjectURL(im.url)
    set({ imagem: null, preview: null, erro: null, crop: null, recortando: false })
  },

  abrirRecorte: () => set({ recortando: true }),

  aplicarRecorte: (crop) => {
    const antes = get().crop
    const mudou = JSON.stringify(antes) !== JSON.stringify(crop)
    set({ crop, recortando: false, ...(mudou ? { preview: null } : {}) })
  },

  ajustar: (parcial) => set((s) => ({ params: { ...s.params, ...parcial } })),

  aplicarPreset: (id) => {
    const p = get().config?.presets.find((x) => x.id === id)
    if (p) set((s) => ({ params: { ...s.params, ...p.valores } }))
  },

  exportar: async () => {
    const { imagem, params, job, crop, preview } = get()
    if (!imagem || job?.estado === 'rodando') return
    const novo = (j: Partial<Job>): Job =>
      ({ id: '', estado: 'rodando', progresso: 0, etapa: 'Iniciando', erro: null, resumo: null, ...j })
    set({ job: novo({}) })
    try {
      const { id } = await api.exportar({ imagem_id: imagem.id, crop, params,
        cores: preview ? coresDe(preview, get().paleta, get().coresManuais) : undefined, nome: nomeBase(imagem.nome) })
      for (;;) {
        const j = await api.job(id)
        if (!get().job) return // usuário fechou
        set({ job: j })
        if (j.estado !== 'rodando') {
          if (j.estado === 'pronto') {
            const a = document.createElement('a')
            a.href = api.urlZip(id)
            a.download = ''
            document.body.appendChild(a)
            a.click()
            a.remove()
          }
          return
        }
        await new Promise((r) => setTimeout(r, 250))
      }
    } catch (e) {
      set({ job: novo({ estado: 'erro', erro: (e as Error).message }) })
    }
  },

  fecharJob: () => set({ job: null }),
}))

/** Preset cujos valores batem todos com os parâmetros atuais. */
export function presetAtivo(config: Config | null, params: Params): string | null {
  if (!config) return null
  const p = config.presets.find((x) =>
    Object.entries(x.valores).every(([k, v]) => {
      if (k === 'mistura' && params.modo === 'tom') return true
      return params[k as keyof Params] === v
    }),
  )
  return p?.id ?? null
}

/** Cor de cada camada: a escolhida à mão, senão a da paleta ativa. */
export function coresDe(preview: Preview, paleta: Paleta, manuais: Record<number, string>): string[] {
  return preview.camadas.map((c, i) => manuais[i] ?? (paleta === 'madeira' ? c.cor_madeira : c.cor_imagem))
}

export function useCores(): string[] {
  const preview = useApp((s) => s.preview)
  const paleta = useApp((s) => s.paleta)
  const manuais = useApp((s) => s.coresManuais)
  return useMemo(() => (preview ? coresDe(preview, paleta, manuais) : []), [preview, paleta, manuais])
}

export function useVisiveis(): boolean[] {
  const n = useApp((s) => s.preview?.camadas.length ?? 0)
  const v = useApp((s) => s.visiveis)
  return useMemo(() => Array.from({ length: n }, (_, i) => v[i] ?? true), [n, v])
}
