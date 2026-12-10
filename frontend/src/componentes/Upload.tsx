import { ImagePlus, Loader2 } from 'lucide-react'
import { useRef, useState } from 'react'
import { useApp } from '../store'

export function Upload() {
  const carregar = useApp((s) => s.abrirArquivo)
  const enviando = useApp((s) => s.enviando)
  const erro = useApp((s) => s.erro)
  const [sobre, setSobre] = useState(false)
  const entrada = useRef<HTMLInputElement>(null)

  const receber = (arquivos: FileList | null) => {
    const f = arquivos?.[0]
    if (f) carregar(f)
  }

  return (
    <div className="quadriculado flex h-full items-center justify-center p-8">
      <div className="w-full max-w-xl">
        <button
          type="button"
          onClick={() => entrada.current?.click()}
          onDragOver={(e) => { e.preventDefault(); setSobre(true) }}
          onDragLeave={() => setSobre(false)}
          onDrop={(e) => { e.preventDefault(); setSobre(false); receber(e.dataTransfer.files) }}
          className={`flex w-full flex-col items-center gap-4 rounded-xl border border-dashed px-8 py-16 transition-colors ${
            sobre ? 'border-destaque bg-destaque/10' : 'border-linha bg-painel hover:border-apagado hover:bg-elevado'
          }`}
        >
          <span className={`flex h-14 w-14 items-center justify-center rounded-xl ${sobre ? 'bg-destaque/20 text-destaque' : 'bg-realce text-suave'}`}>
            {enviando ? <Loader2 size={26} className="animate-spin" /> : <ImagePlus size={26} />}
          </span>
          <span className="text-center">
            <span className="block text-base font-medium text-texto">
              {enviando ? 'Enviando imagem…' : 'Arraste uma imagem para cá'}
            </span>
            <span className="mt-1 block text-suave">ou clique para escolher · JPG, PNG, WebP ou um projeto salvo (.json)</span>
          </span>
        </button>
        <input ref={entrada} type="file" accept="image/*,.json,application/json" hidden onChange={(e) => { receber(e.target.files); e.target.value = '' }} />
        {erro && <p role="alert" className="mt-4 rounded-md border border-perigo/40 bg-perigo/10 px-3 py-2 text-perigo">{erro}</p>}
        <ul className="mt-6 grid grid-cols-3 gap-3 text-[12px] text-suave">
          <li className="rounded-lg border border-linha bg-painel p-3"><b className="block text-texto font-medium mb-0.5">Paisagem</b>Tons claros vão pro fundo, escuros pra frente.</li>
          <li className="rounded-lg border border-linha bg-painel p-3"><b className="block text-texto font-medium mb-0.5">Retrato e pet</b>A IA estima o relevo e o tom mantém os traços.</li>
          <li className="rounded-lg border border-linha bg-painel p-3"><b className="block text-texto font-medium mb-0.5">Fundo liso</b>É detectado sozinho e vira a camada de trás.</li>
        </ul>
      </div>
    </div>
  )
}
