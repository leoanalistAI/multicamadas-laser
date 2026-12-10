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

/** O que o desfazer guarda: tudo que o usuário ajusta. */
interface Foto {
  params: Params
  crop: number[] | null
  paleta: Paleta
  coresManuais: Record<number, string>
  visiveis: Record<number, boolean>
}

interface Projeto extends Foto {
  app: 'multicamadas'
  versao: 1
  imagem: { nome: string; dados: string }
}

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
  passado: Foto[]
  futuro: Foto[]

  desfazer: () => void
  refazer: () => void
  salvarProjeto: () => Promise<void>
  abrirArquivo: (arquivo: File) => Promise<void>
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

const foto = (s: Estado): Foto => ({
  params: s.params, crop: s.crop, paleta: s.paleta, coresManuais: s.coresManuais, visiveis: s.visiveis,
})

// Mudanças seguidas no mesmo controle (arrastar um slider, girar o seletor de cor) viram um passo só.
let ultimaChave = ''
let ultimoTempo = 0
function registrar(get: () => Estado, set: (p: Partial<Estado>) => void, chave: string) {
  const agora = Date.now()
  const junta = chave === ultimaChave && agora - ultimoTempo < 800
  ultimaChave = chave
  ultimoTempo = agora
  if (junta) return
  set({ passado: [...get().passado.slice(-99), foto(get())], futuro: [] })
}
const zerarHistorico = () => { ultimaChave = '' }

const lerDataUrl = (f: Blob) =>
  new Promise<string>((ok, falha) => {
    const r = new FileReader()
    r.onload = () => ok(r.result as string)
    r.onerror = () => falha(r.error)
    r.readAsDataURL(f)
  })

function baixar(blob: Blob, nome: string) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = nome
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}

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
  passado: [],
  futuro: [],

  desfazer: () => {
    const { passado, futuro } = get()
    if (!passado.length) return
    zerarHistorico()
    const alvo = passado[passado.length - 1]
    const mudouCrop = JSON.stringify(alvo.crop) !== JSON.stringify(get().crop)
    set({ ...alvo, passado: passado.slice(0, -1), futuro: [...futuro, foto(get())], ...(mudouCrop ? { preview: null } : {}) })
  },
  refazer: () => {
    const { passado, futuro } = get()
    if (!futuro.length) return
    zerarHistorico()
    const alvo = futuro[futuro.length - 1]
    const mudouCrop = JSON.stringify(alvo.crop) !== JSON.stringify(get().crop)
    set({ ...alvo, futuro: futuro.slice(0, -1), passado: [...passado, foto(get())], ...(mudouCrop ? { preview: null } : {}) })
  },

  salvarProjeto: async () => {
    const s = get()
    if (!s.imagem) return
    const projeto: Projeto = {
      app: 'multicamadas', versao: 1, ...foto(s),
      imagem: { nome: s.imagem.nome, dados: await lerDataUrl(s.imagem.arquivo) },
    }
    baixar(new Blob([JSON.stringify(projeto)], { type: 'application/json' }), `${nomeBase(s.imagem.nome)}.multicamadas.json`)
  },

  /** Imagem nova ou arquivo de projeto (.json): decide pelo conteúdo. */
  abrirArquivo: async (arquivo) => {
    if (!/\.json$/i.test(arquivo.name) && arquivo.type !== 'application/json') return get().carregarImagem(arquivo)
    set({ enviando: true, erro: null })
    try {
      const p = JSON.parse(await arquivo.text()) as Partial<Projeto>
      if (p.app !== 'multicamadas' || !p.imagem?.dados || !p.params) throw new Error('Esse arquivo não é um projeto do Multicamadas.')
      const blob = await (await fetch(p.imagem.dados)).blob()
      const img = new File([blob], p.imagem.nome || 'imagem', { type: blob.type })
      const info = await api.enviarImagem(img)
      const antiga = get().imagem
      if (antiga) URL.revokeObjectURL(antiga.url)
      zerarHistorico()
      set({
        imagem: { ...info, nome: img.name, url: URL.createObjectURL(img), arquivo: img },
        params: { ...(get().config?.padrao ?? PADRAO), ...p.params },
        crop: p.crop ?? null,
        paleta: p.paleta === 'madeira' ? 'madeira' : 'imagem',
        coresManuais: p.coresManuais ?? {},
        visiveis: p.visiveis ?? {},
        preview: null, recortando: false, camadaAberta: null, passado: [], futuro: [],
      })
    } catch (e) {
      set({ erro: e instanceof SyntaxError ? 'Não consegui ler esse arquivo de projeto.' : (e as Error).message })
    } finally {
      set({ enviando: false })
    }
  },

  definir: (parcial) => {
    if (parcial.paleta && parcial.paleta !== get().paleta) registrar(get, set, 'paleta')
    set(parcial)
  },
  alternarVisivel: (i) => {
    registrar(get, set, `visivel${i}:${Date.now()}`)
    set((s) => ({ visiveis: { ...s.visiveis, [i]: !(s.visiveis[i] ?? true) } }))
  },
  mostrarTodas: () => { registrar(get, set, 'mostrarTodas'); set({ visiveis: {} }) },
  pintar: (i, cor) => {
    registrar(get, set, `cor${i}`)
    set((s) => ({ coresManuais: { ...s.coresManuais, [i]: cor } }))
  },
  limparCores: () => { registrar(get, set, 'limparCores'); set({ coresManuais: {} }) },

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
        passado: [],
        futuro: [],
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
    if (mudou && get().preview) registrar(get, set, `crop:${Date.now()}`)
    set({ crop, recortando: false, ...(mudou ? { preview: null } : {}) })
  },

  ajustar: (parcial) => {
    registrar(get, set, 'p:' + Object.keys(parcial).join(','))
    set((s) => ({ params: { ...s.params, ...parcial } }))
  },

  aplicarPreset: (id) => {
    const p = get().config?.presets.find((x) => x.id === id)
    if (!p) return
    registrar(get, set, `preset:${id}:${Date.now()}`)
    set((s) => ({ params: { ...s.params, ...p.valores } }))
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
