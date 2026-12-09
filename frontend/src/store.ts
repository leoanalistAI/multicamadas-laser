import { create } from 'zustand'
import { api, type Config, type Job, type Params, type Preview, type Saude } from './api'

export interface Imagem {
  id: string
  nome: string
  largura: number
  altura: number
  url: string
  arquivo: File
}

interface Estado {
  config: Config | null
  saude: Saude | null
  imagem: Imagem | null
  enviando: boolean
  params: Params
  preview: Preview | null
  calculando: boolean
  erro: string | null
  job: Job | null

  iniciar: () => Promise<void>
  carregarImagem: (arquivo: File) => Promise<void>
  fecharImagem: () => void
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
  params: PADRAO,
  preview: null,
  calculando: false,
  erro: null,
  job: null,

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
    set({ imagem: null, preview: null, erro: null })
  },

  ajustar: (parcial) => set((s) => ({ params: { ...s.params, ...parcial } })),

  aplicarPreset: (id) => {
    const p = get().config?.presets.find((x) => x.id === id)
    if (p) set((s) => ({ params: { ...s.params, ...p.valores } }))
  },

  exportar: async () => {
    const { imagem, params, job } = get()
    if (!imagem || job?.estado === 'rodando') return
    const novo = (j: Partial<Job>): Job =>
      ({ id: '', estado: 'rodando', progresso: 0, etapa: 'Iniciando', erro: null, resumo: null, ...j })
    set({ job: novo({}) })
    try {
      const { id } = await api.exportar({ imagem_id: imagem.id, crop: null, params, nome: nomeBase(imagem.nome) })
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
