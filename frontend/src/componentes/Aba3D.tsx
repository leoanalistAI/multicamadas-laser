import { RotateCcw } from 'lucide-react'
import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import type { Camada } from '../api'
import { useApp } from '../store'
import { Deslizante } from './controles'

interface Cena {
  renderer: THREE.WebGLRenderer
  camera: THREE.PerspectiveCamera
  controles: OrbitControls
  grupo: THREE.Group
  malhas: THREE.Mesh[]
  pedir: () => void
  enquadrar: () => void
  tamanho: { w: number; h: number; z: number }
}

function forma(c: Camada): THREE.Shape[] {
  // SVG tem y pra baixo; no 3D, pra cima
  const v = (p: [number, number]) => new THREE.Vector2(p[0], -p[1])
  return c.poligonos.map((pol) => {
    const s = new THREE.Shape(pol.e.map(v))
    s.holes = pol.f.map((f) => new THREE.Path(f.map(v)))
    return s
  })
}

/** Camadas empilhadas com a espessura real do material (1 unidade = 1 mm). */
export default function Aba3D(props: { camadas: Camada[]; cores: string[]; visiveis: boolean[]; larguraMm: number; alturaMm: number; espessura: number }) {
  const { camadas, cores, visiveis, larguraMm, alturaMm, espessura } = props
  const explodir = useApp((s) => s.explodir)
  const definir = useApp((s) => s.definir)
  const caixa = useRef<HTMLDivElement>(null)
  const cena = useRef<Cena | null>(null)

  // monta a cena uma vez
  useEffect(() => {
    const el = caixa.current!
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1))
    el.appendChild(renderer.domElement)
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(32, 1, 1, 20000)
    scene.add(new THREE.HemisphereLight(0xffffff, 0x30343c, 1.5))
    const sol = new THREE.DirectionalLight(0xffffff, 2.2)
    sol.position.set(-0.6, 0.9, 1.2)
    camera.add(sol) // a luz acompanha a câmera: o relevo fica legível de qualquer ângulo
    scene.add(camera)
    const grupo = new THREE.Group()
    scene.add(grupo)
    const controles = new OrbitControls(camera, renderer.domElement)
    controles.enableDamping = true
    controles.dampingFactor = 0.12

    let pendente = 0
    const desenhar = () => {
      pendente = 0
      if (controles.update()) pedir()
      renderer.render(scene, camera)
    }
    const pedir = () => { if (!pendente) pendente = requestAnimationFrame(desenhar) }
    controles.addEventListener('change', pedir)

    const c: Cena = {
      renderer, camera, controles, grupo, malhas: [], pedir, tamanho: { w: 200, h: 200, z: 20 },
      enquadrar: () => {
        const { w, h, z } = c.tamanho
        const fov = (camera.fov * Math.PI) / 180
        const d = Math.max(h / 2 / Math.tan(fov / 2), w / 2 / Math.tan(fov / 2) / camera.aspect) * 1.25 + z
        controles.target.set(0, 0, 0)
        camera.position.set(d * 0.42, -d * 0.18, d * 0.88)
        camera.up.set(0, 1, 0)
        controles.update()
        pedir()
      },
    }
    cena.current = c

    const obs = new ResizeObserver(() => {
      const { width, height } = el.getBoundingClientRect()
      if (!width || !height) return
      renderer.setSize(width, height)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
      pedir()
    })
    obs.observe(el)
    return () => {
      obs.disconnect()
      cancelAnimationFrame(pendente)
      controles.dispose()
      c.malhas.forEach((m) => { m.geometry.dispose(); (m.material as THREE.Material[]).forEach((x) => x.dispose()) })
      renderer.dispose()
      renderer.domElement.remove()
      cena.current = null
    }
  }, [])

  // geometria: só refaz quando as camadas ou a espessura mudam
  const proporcaoAnterior = useRef(0)
  useEffect(() => {
    const c = cena.current
    if (!c) return
    c.malhas.forEach((m) => { c.grupo.remove(m); m.geometry.dispose(); (m.material as THREE.Material[]).forEach((x) => x.dispose()) })
    c.malhas = camadas.map((cam) => {
      const geo = new THREE.ExtrudeGeometry(forma(cam), { depth: espessura, bevelEnabled: false, curveSegments: 1 })
      geo.translate(-larguraMm / 2, alturaMm / 2, 0)
      const face = new THREE.MeshStandardMaterial({ roughness: 0.85, metalness: 0 })
      const lado = new THREE.MeshStandardMaterial({ roughness: 0.95, metalness: 0 }) // borda queimada do laser
      const m = new THREE.Mesh(geo, [face, lado])
      c.grupo.add(m)
      return m
    })
    c.tamanho = { w: larguraMm, h: alturaMm, z: camadas.length * espessura }
    const chave = larguraMm / alturaMm + camadas.length * 1000
    if (Math.abs(chave - proporcaoAnterior.current) > 0.01) c.enquadrar() // não mexe na câmera a cada slider
    proporcaoAnterior.current = chave
    c.pedir()
  }, [camadas, espessura, larguraMm, alturaMm])

  // cor, visibilidade e explosão: sem refazer geometria
  useEffect(() => {
    const c = cena.current
    if (!c) return
    const passo = espessura + explodir
    c.tamanho.z = c.malhas.length * passo // a vista inicial considera a pilha explodida
    const meio = ((c.malhas.length - 1) * passo + espessura) / 2
    c.malhas.forEach((m, i) => {
      const [face, lado] = m.material as THREE.MeshStandardMaterial[]
      face.color.set(cores[i] ?? '#888888')
      lado.color.set(cores[i] ?? '#888888').multiplyScalar(0.45)
      m.visible = visiveis[i] ?? true
      m.position.z = i * passo - meio
    })
    c.pedir()
  }, [camadas, cores, visiveis, explodir, espessura])

  return (
    <div className="relative h-full w-full">
      <div ref={caixa} className="absolute inset-0 cursor-grab active:cursor-grabbing" role="img" aria-label="Visualização 3D das camadas empilhadas" />
      <div className="absolute bottom-4 left-1/2 flex w-[360px] -translate-x-1/2 items-end gap-3 rounded-lg border border-linha bg-painel/95 px-4 py-3 shadow-xl backdrop-blur">
        <div className="flex-1">
          <Deslizante rotulo="Explodir" unidade="mm" valor={explodir} min={0} max={60} passo={1}
            dica="Afasta as camadas para ver cada uma separada."
            onChange={(v) => definir({ explodir: v })} />
        </div>
        <button type="button" onClick={() => cena.current?.enquadrar()} title="Voltar à vista inicial" aria-label="Voltar à vista inicial"
          className="mb-0.5 rounded-md border border-linha p-1.5 text-suave hover:bg-elevado hover:text-texto">
          <RotateCcw size={14} />
        </button>
      </div>
      <p className="pointer-events-none absolute left-4 top-3 text-[11px] text-apagado">
        Arraste para girar · roda do mouse para zoom · botão direito para mover
      </p>
    </div>
  )
}
