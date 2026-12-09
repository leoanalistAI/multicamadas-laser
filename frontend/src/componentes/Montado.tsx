import { useEffect, useRef, useState } from 'react'
import type { Camada } from '../api'

const cacheImg = new Map<string, Promise<HTMLImageElement>>()
function carregar(src: string) {
  let p = cacheImg.get(src)
  if (!p) {
    p = new Promise((ok, falha) => {
      const im = new Image()
      im.onload = () => ok(im)
      im.onerror = falha
      im.src = src
    })
    cacheImg.set(src, p)
    if (cacheImg.size > 40) cacheImg.delete(cacheImg.keys().next().value!)
  }
  return p
}

/** Quadro empilhado: cada camada pintada com a sua cor, com sombra na de trás
 *  (mesma receita do preview do script: sombra de 0,75 mm deslocada 0,75 mm). */
export function Montado(props: { camadas: Camada[]; cores: string[]; visiveis?: boolean[]; larguraMm: number; proporcao: number }) {
  const { camadas, cores, visiveis, larguraMm, proporcao } = props
  const caixa = useRef<HTMLDivElement>(null)
  const tela = useRef<HTMLCanvasElement>(null)
  const [tam, setTam] = useState({ w: 0, h: 0 })

  useEffect(() => {
    const el = caixa.current!
    const medir = () => {
      const { width, height } = el.getBoundingClientRect()
      const w = Math.min(width, height * proporcao)
      setTam({ w: Math.floor(w), h: Math.floor(w / proporcao) })
    }
    medir()
    const obs = new ResizeObserver(medir)
    obs.observe(el)
    return () => obs.disconnect()
  }, [proporcao])

  useEffect(() => {
    if (!tam.w) return
    let vivo = true
    Promise.all(camadas.map((c) => carregar(c.mascara))).then((imgs) => {
      const cv = tela.current
      if (!vivo || !cv) return
      const dpr = Math.min(2, window.devicePixelRatio || 1)
      const W = Math.round(tam.w * dpr), H = Math.round(tam.h * dpr)
      cv.width = W
      cv.height = H
      const ctx = cv.getContext('2d')!
      ctx.fillStyle = '#1e1e1e'
      ctx.fillRect(0, 0, W, H)
      const aux = document.createElement('canvas')
      aux.width = W
      aux.height = H
      const a = aux.getContext('2d')!
      const mm = W / larguraMm
      imgs.forEach((im, i) => {
        if (visiveis && !visiveis[i]) return
        a.globalCompositeOperation = 'source-over'
        a.clearRect(0, 0, W, H)
        a.drawImage(im, 0, 0, W, H)
        a.globalCompositeOperation = 'source-in'
        a.fillStyle = cores[i] ?? '#888'
        a.fillRect(0, 0, W, H)
        ctx.shadowColor = 'rgba(0,0,0,0.63)'
        ctx.shadowBlur = 1.5 * mm
        ctx.shadowOffsetX = ctx.shadowOffsetY = 0.75 * mm
        ctx.drawImage(aux, 0, 0)
      })
      ctx.shadowColor = 'transparent'
    })
    return () => { vivo = false }
  }, [camadas, cores, visiveis, tam, larguraMm])

  return (
    <div ref={caixa} className="flex h-full w-full items-center justify-center">
      <canvas
        ref={tela}
        role="img"
        aria-label="Preview do quadro montado"
        style={{ width: tam.w, height: tam.h }}
        className="rounded-sm shadow-[0_20px_60px_-10px_rgba(0,0,0,0.8)] ring-1 ring-black/60"
      />
    </div>
  )
}
