import { Check, Maximize } from 'lucide-react'
import { useState } from 'react'
import ReactCrop, { centerCrop, makeAspectCrop, type PercentCrop } from 'react-image-crop'
import 'react-image-crop/dist/ReactCrop.css'
import { useApp } from '../store'

const PROPORCOES: { rotulo: string; valor: number | undefined }[] = [
  { rotulo: 'Livre', valor: undefined },
  { rotulo: '1:1', valor: 1 },
  { rotulo: '3:4', valor: 3 / 4 },
  { rotulo: '2:3', valor: 2 / 3 },
  { rotulo: '1:2', valor: 1 / 2 },
  { rotulo: '4:3', valor: 4 / 3 },
  { rotulo: '3:2', valor: 3 / 2 },
  { rotulo: '16:9', valor: 16 / 9 },
]

const n = (v: number, casas = 0) => v.toLocaleString('pt-BR', { maximumFractionDigits: casas })

/** Recorte antes de processar: a área escolhida vira o quadro inteiro. */
export function Recorte() {
  const imagem = useApp((s) => s.imagem)!
  const atual = useApp((s) => s.crop)
  const largura = useApp((s) => s.params.largura)
  const aplicar = useApp((s) => s.aplicarRecorte)
  const [proporcao, setProporcao] = useState<number | undefined>(undefined)
  const [crop, setCrop] = useState<PercentCrop | undefined>(
    // sem seleção inicial: o primeiro arrasto desenha a área
    atual ? { unit: '%', x: atual[0] * 100, y: atual[1] * 100, width: atual[2] * 100, height: atual[3] * 100 } : undefined,
  )

  const mudarProporcao = (p: number | undefined) => {
    setProporcao(p)
    if (p) setCrop(centerCrop(makeAspectCrop({ unit: '%', width: 90 }, p, imagem.largura, imagem.altura), imagem.largura, imagem.altura))
  }

  const c = crop && crop.width >= 2 && crop.height >= 2 ? crop : undefined
  const inteira = !c || (c.width > 99.5 && c.height > 99.5)
  const pxL = Math.round(((c?.width ?? 100) / 100) * imagem.largura)
  const pxA = Math.round(((c?.height ?? 100) / 100) * imagem.altura)
  const pxMm = pxL / largura
  const confirmar = () =>
    aplicar(inteira ? null : [c!.x / 100, c!.y / 100, c!.width / 100, c!.height / 100])

  return (
    <div className="quadriculado flex h-full flex-col">
      <div className="flex shrink-0 flex-wrap items-center gap-3 border-b border-linha bg-painel px-4 py-2.5">
        <span className="font-medium">Recortar</span>
        <span className="text-suave">Arraste sobre a imagem para escolher a área que vira o quadro. Arrastar fora da seleção desenha outra.</span>
        <span className="flex-1" />
        <div className="flex gap-0.5 rounded-md border border-linha bg-base p-0.5" role="radiogroup" aria-label="Proporção">
          {PROPORCOES.map((p) => (
            <button key={p.rotulo} type="button" role="radio" aria-checked={proporcao === p.valor}
              onClick={() => mudarProporcao(p.valor)}
              className={`rounded px-2 py-1 ${proporcao === p.valor ? 'bg-realce text-texto' : 'text-suave hover:text-texto'}`}>
              {p.rotulo}
            </button>
          ))}
        </div>
      </div>

      <div className="flex min-h-0 flex-1 items-center justify-center p-6">
        <ReactCrop crop={crop} aspect={proporcao} keepSelection ruleOfThirds minWidth={20} minHeight={20}
          onChange={(_, pct) => setCrop(pct)}>
          <img src={imagem.url} alt="Imagem enviada" draggable={false}
            style={{ maxHeight: 'calc(100vh - 210px)', maxWidth: '100%', display: 'block' }} />
        </ReactCrop>
      </div>

      <div className="flex shrink-0 items-center gap-4 border-t border-linha bg-painel px-4 py-2.5">
        <span className="tabular-nums text-suave">
          <b className="font-medium text-texto">{n(pxL)} × {n(pxA)} px</b>{inteira ? ' (imagem inteira)' : ''}
          {' · '}
          <span className={pxMm < 4 ? 'text-destaque-forte' : ''}>
            {n(pxMm, 1)} px por mm a {n(largura)} mm de largura{pxMm < 4 ? ' (baixo: o ideal é 4 ou mais)' : ''}
          </span>
        </span>
        <span className="flex-1" />
        <button type="button" onClick={() => aplicar(null)}
          className="flex items-center gap-1.5 rounded-md border border-linha px-3 py-1.5 text-suave hover:bg-elevado hover:text-texto">
          <Maximize size={14} /> Usar a imagem inteira
        </button>
        <button type="button" onClick={confirmar} disabled={!c}
          className="flex items-center gap-1.5 rounded-md bg-destaque px-3 py-1.5 font-medium text-black hover:bg-destaque-forte disabled:opacity-50">
          <Check size={14} /> Aplicar recorte
        </button>
      </div>
    </div>
  )
}
