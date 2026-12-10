import { AlertTriangle, Loader2 } from 'lucide-react'
import { lazy, Suspense, useEffect } from 'react'
import { AvisoExportacao, BarraTopo } from './componentes/BarraTopo'
import { Montado } from './componentes/Montado'
import { AbaCamadas } from './componentes/AbaCamadas'
import { Painel } from './componentes/Painel'
import { PainelCamadas } from './componentes/PainelCamadas'
import { Recorte } from './componentes/Recorte'
import { Upload } from './componentes/Upload'
import { useApp, useCores, useVisiveis, type Aba } from './store'

const Aba3D = lazy(() => import('./componentes/Aba3D'))
const ABAS: { id: Aba; nome: string }[] = [
  { id: 'montado', nome: 'Montado' },
  { id: '3d', nome: '3D' },
  { id: 'camadas', nome: 'Camadas' },
]
import { usePreview } from './usePreview'

const n = (v: number, casas = 0) => v.toLocaleString('pt-BR', { maximumFractionDigits: casas })

function AvisoResolucao() {
  const preview = useApp((s) => s.preview)
  const largura = useApp((s) => s.params.largura)
  if (!preview) return null
  const pxMm = preview.px_fonte[0] / largura
  if (pxMm >= 4) return null
  return (
    <div role="alert" className="flex items-center gap-2 rounded-md border border-destaque/40 bg-destaque/10 px-3 py-1.5 text-[12px] text-destaque-forte">
      <AlertTriangle size={14} className="shrink-0" />
      Resolução baixa: {n(pxMm, 1)} px por mm. Para {n(largura)} mm de largura, use uma imagem com pelo menos {n(largura * 4)} px
      de largura (esta tem {n(preview.px_fonte[0])}) ou diminua o quadro para {n(Math.floor(preview.px_fonte[0] / 4))} mm.
    </div>
  )
}

function Rodape() {
  const preview = useApp((s) => s.preview)
  const calculando = useApp((s) => s.calculando)
  const ind = preview?.indicadores
  return (
    <footer className="flex h-8 shrink-0 items-center gap-4 border-t border-linha bg-painel px-4 text-[12px] text-suave">
      {ind && (
        <>
          <span><b className="font-medium text-texto">{n(ind.largura_mm)} × {n(ind.altura_mm)} mm</b></span>
          <span>{n(ind.profundidade_mm, 1)} mm de profundidade</span>
          {preview.recorte_fundo && <span>Fundo liso detectado, figura recortada</span>}
        </>
      )}
      <span className="flex-1" />
      {calculando
        ? <span className="flex items-center gap-1.5"><Loader2 size={12} className="animate-spin" /> Recalculando…</span>
        : preview && <span className="text-apagado">Preview em {n(ind!.px_mm, 1)} px/mm · {preview.tempo_ms} ms</span>}
    </footer>
  )
}

function Area() {
  const preview = useApp((s) => s.preview)
  const erro = useApp((s) => s.erro)
  const calculando = useApp((s) => s.calculando)
  const saude = useApp((s) => s.saude)
  const modo = useApp((s) => s.params.modo)
  const aba = useApp((s) => s.aba)
  const espessura = useApp((s) => s.params.espessura)
  const definir = useApp((s) => s.definir)
  const cores = useCores()
  const visiveis = useVisiveis()
  const carregando = <div className="flex h-full items-center justify-center text-suave"><Loader2 size={20} className="animate-spin text-destaque" /></div>

  return (
    <main className="quadriculado relative flex min-w-0 flex-1 flex-col">
      <div className="flex shrink-0 items-center justify-center pt-3">
        <div className="flex gap-0.5 rounded-lg border border-linha bg-painel p-0.5" role="tablist" aria-label="Visualização">
          {ABAS.map((a) => (
            <button key={a.id} type="button" role="tab" aria-selected={aba === a.id} onClick={() => definir({ aba: a.id })}
              className={`rounded-md px-4 py-1 transition-colors ${aba === a.id ? 'bg-realce text-texto shadow-sm' : 'text-suave hover:text-texto'}`}>
              {a.nome}
            </button>
          ))}
        </div>
      </div>
      <div className="flex flex-col gap-2 px-6 pt-3 empty:hidden">
        <AvisoResolucao />
        {erro && (
          <div role="alert" className="flex items-center gap-2 rounded-md border border-perigo/40 bg-perigo/10 px-3 py-1.5 text-[12px] text-perigo">
            <AlertTriangle size={14} className="shrink-0" /> {erro}
          </div>
        )}
      </div>
      <div className={`min-h-0 flex-1 ${aba === '3d' ? '' : 'p-6'} transition-opacity ${calculando && preview ? 'opacity-70' : ''}`}>
        {preview && aba === 'montado' ? (
          <Montado
            camadas={preview.camadas}
            cores={cores}
            visiveis={visiveis}
            larguraMm={preview.indicadores.largura_mm}
            proporcao={preview.px[0] / preview.px[1]}
          />
        ) : preview && aba === '3d' ? (
          <Suspense fallback={carregando}>
            <Aba3D camadas={preview.camadas} cores={cores} visiveis={visiveis} espessura={espessura}
              larguraMm={preview.indicadores.largura_mm} alturaMm={preview.indicadores.altura_mm} />
          </Suspense>
        ) : preview ? (
          <AbaCamadas camadas={preview.camadas} cores={cores} w={preview.indicadores.largura_mm} h={preview.indicadores.altura_mm} />
        ) : !erro && (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-suave">
            <Loader2 size={22} className="animate-spin text-destaque" />
            {modo === 'ia' && saude?.ia === 'carregando' ? 'Esperando o modelo de IA carregar…' : 'Calculando as camadas…'}
          </div>
        )}
      </div>
      <AvisoExportacao />
    </main>
  )
}

export default function App() {
  const iniciar = useApp((s) => s.iniciar)
  const imagem = useApp((s) => s.imagem)
  const carregar = useApp((s) => s.abrirArquivo)
  const recortando = useApp((s) => s.recortando)
  useEffect(() => { iniciar() }, [iniciar])
  useEffect(() => {
    const tecla = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey)) return
      const s = useApp.getState()
      const k = e.key.toLowerCase()
      const alvo = e.target as HTMLElement
      const digitando = alvo instanceof HTMLInputElement && alvo.type !== 'range' && alvo.type !== 'color'
      if (k === 's' && s.imagem) { e.preventDefault(); s.salvarProjeto() }
      else if (digitando || s.recortando) return
      else if (k === 'z' && !e.shiftKey) { e.preventDefault(); s.desfazer() }
      else if ((k === 'z' && e.shiftKey) || k === 'y') { e.preventDefault(); s.refazer() }
    }
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [])
  usePreview()

  return (
    <div
      className="flex h-full flex-col"
      onDragOver={(e) => e.preventDefault()}
      onDrop={(e) => { e.preventDefault(); const f = e.dataTransfer.files?.[0]; if (f && imagem) carregar(f) }}
    >
      <BarraTopo />
      {imagem && recortando ? (
        <div className="min-h-0 flex-1"><Recorte key={imagem.id} /></div>
      ) : imagem ? (
        <>
          <div className="flex min-h-0 flex-1">
            <Painel />
            <Area />
            <PainelCamadas />
          </div>
          <Rodape />
        </>
      ) : (
        <div className="min-h-0 flex-1"><Upload /></div>
      )}
    </div>
  )
}
