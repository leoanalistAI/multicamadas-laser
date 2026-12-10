import { AlertCircle, CheckCircle2, Crop, Download, FolderOpen, ImageUp, Layers, Loader2, Redo2, Save, Undo2, X } from 'lucide-react'
import { useRef } from 'react'
import { useApp } from '../store'

function SeloIA() {
  const saude = useApp((s) => s.saude)
  if (!saude) return null
  const mapa = {
    carregando: { cor: 'text-suave', ponto: 'bg-destaque animate-pulse', txt: 'IA carregando' },
    pronto: { cor: 'text-suave', ponto: 'bg-ok', txt: 'IA pronta' },
    indisponivel: { cor: 'text-suave', ponto: 'bg-perigo', txt: 'IA indisponível' },
  }[saude.ia]
  return (
    <span className={`flex items-center gap-1.5 text-[12px] ${mapa.cor}`} title={saude.motivo || 'Depth Anything V2 Small'}>
      <span className={`h-1.5 w-1.5 rounded-full ${mapa.ponto}`} />
      {mapa.txt}
    </span>
  )
}

const BOTAO = 'flex items-center gap-1.5 rounded-md border border-linha px-2.5 py-1.5 text-suave hover:bg-elevado hover:text-texto'
const ICONE = 'rounded-md p-1.5 text-suave hover:bg-elevado hover:text-texto disabled:opacity-30 disabled:hover:bg-transparent'

export function BarraTopo() {
  const imagem = useApp((s) => s.imagem)
  const preview = useApp((s) => s.preview)
  const job = useApp((s) => s.job)
  const exportar = useApp((s) => s.exportar)
  const abrirArquivo = useApp((s) => s.abrirArquivo)
  const salvar = useApp((s) => s.salvarProjeto)
  const desfazer = useApp((s) => s.desfazer)
  const refazer = useApp((s) => s.refazer)
  const podeDesfazer = useApp((s) => s.passado.length > 0)
  const podeRefazer = useApp((s) => s.futuro.length > 0)
  const abrirRecorte = useApp((s) => s.abrirRecorte)
  const temCrop = useApp((s) => s.crop !== null)
  const entrada = useRef<HTMLInputElement>(null)
  const rodando = job?.estado === 'rodando'

  return (
    <header className="flex h-12 shrink-0 items-center gap-3 border-b border-linha bg-painel px-4">
      <span className="flex items-center gap-2 font-semibold tracking-tight">
        <Layers size={18} className="text-destaque" />
        Multicamadas
      </span>
      {imagem && (
        <>
          <span className="h-4 w-px bg-linha" />
          <span className="max-w-[260px] truncate text-suave" title={imagem.nome}>{imagem.nome}</span>
        </>
      )}
      <span className="flex-1" />
      <SeloIA />
      <input ref={entrada} type="file" accept="image/*,.json,application/json" hidden
        onChange={(e) => { const f = e.target.files?.[0]; if (f) abrirArquivo(f); e.target.value = '' }} />
      {!imagem && (
        <button type="button" onClick={() => entrada.current?.click()} className={BOTAO}><FolderOpen size={14} /> Abrir projeto</button>
      )}
      {imagem && (
        <>
          <span className="flex items-center gap-0.5">
            <button type="button" onClick={desfazer} disabled={!podeDesfazer} className={ICONE} title="Desfazer (Ctrl+Z)" aria-label="Desfazer"><Undo2 size={15} /></button>
            <button type="button" onClick={refazer} disabled={!podeRefazer} className={ICONE} title="Refazer (Ctrl+Shift+Z)" aria-label="Refazer"><Redo2 size={15} /></button>
          </span>
          <span className="h-4 w-px bg-linha" />
          <button type="button" onClick={abrirRecorte} className={BOTAO}>
            <Crop size={14} /> Recortar
            {temCrop && <span className="h-1.5 w-1.5 rounded-full bg-destaque" title="Recorte aplicado" />}
          </button>
          <button type="button" onClick={() => entrada.current?.click()} className={BOTAO} title="Abrir outra imagem ou um projeto salvo (.json)">
            <ImageUp size={14} /> Abrir
          </button>
          <button type="button" onClick={salvar} className={BOTAO} title="Salvar projeto: imagem + ajustes num arquivo .json (Ctrl+S)">
            <Save size={14} /> Salvar
          </button>
          <button type="button" onClick={exportar} disabled={!preview || rodando}
            className="flex items-center gap-1.5 rounded-md bg-destaque px-3 py-1.5 font-medium text-black hover:bg-destaque-forte disabled:opacity-50">
            {rodando ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
            Exportar
          </button>
        </>
      )}
    </header>
  )
}

export function AvisoExportacao() {
  const job = useApp((s) => s.job)
  const fechar = useApp((s) => s.fecharJob)
  if (!job) return null
  const ind = job.resumo?.indicadores
  return (
    <div role="status" aria-live="polite"
      className="absolute bottom-5 right-5 z-20 w-[340px] rounded-lg border border-linha bg-elevado p-4 shadow-2xl">
      <div className="flex items-start gap-2.5">
        {job.estado === 'rodando' && <Loader2 size={16} className="mt-0.5 shrink-0 animate-spin text-destaque" />}
        {job.estado === 'pronto' && <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-ok" />}
        {job.estado === 'erro' && <AlertCircle size={16} className="mt-0.5 shrink-0 text-perigo" />}
        <div className="min-w-0 flex-1">
          <div className="font-medium">
            {job.estado === 'rodando' && 'Exportando em resolução cheia'}
            {job.estado === 'pronto' && 'ZIP pronto'}
            {job.estado === 'erro' && 'A exportação falhou'}
          </div>
          <div className="mt-0.5 text-[12px] text-suave">
            {job.estado === 'rodando' && job.etapa}
            {job.estado === 'erro' && job.erro}
            {job.estado === 'pronto' && ind &&
              `${job.resumo!.camadas.length} SVGs · ${ind.largura_mm.toLocaleString('pt-BR')} × ${ind.altura_mm.toLocaleString('pt-BR')} mm · ${ind.pecas} peças. O download começou; `}
            {job.estado === 'pronto' && <a className="text-destaque hover:underline" href={`/api/exportar/${job.id}/zip`} download>baixar de novo</a>}
          </div>
        </div>
        {job.estado !== 'rodando' && (
          <button type="button" onClick={fechar} aria-label="Fechar aviso" className="text-apagado hover:text-texto"><X size={14} /></button>
        )}
      </div>
      {job.estado === 'rodando' && (
        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-realce" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={job.progresso}>
          <div className="h-full rounded-full bg-destaque transition-[width] duration-200" style={{ width: `${job.progresso}%` }} />
        </div>
      )}
    </div>
  )
}
