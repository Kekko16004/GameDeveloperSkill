// Puts one level's Settings (quality.ts) on a Babylon scene: pixel ratio, shadows, bloom, far-draw of small things.
// Textures are not touched here: whatever makes or loads a texture asks `scaledSize(px, settings)` (quality.ts).
// Adapted from the method of mango-gamedev (MIT).
import type { AbstractEngine } from "@babylonjs/core/Engines/abstractEngine"
import type { Scene } from "@babylonjs/core/scene"
import type { Camera } from "@babylonjs/core/Cameras/camera"
import type { DirectionalLight } from "@babylonjs/core/Lights/directionalLight"
import type { AbstractMesh } from "@babylonjs/core/Meshes/abstractMesh"
import { ShadowGenerator } from "@babylonjs/core/Lights/Shadows/shadowGenerator"
import { CascadedShadowGenerator } from "@babylonjs/core/Lights/Shadows/cascadedShadowGenerator"
import "@babylonjs/core/Lights/Shadows/shadowGeneratorSceneComponent"
import { DefaultRenderingPipeline } from "@babylonjs/core/PostProcesses/RenderPipeline/Pipelines/defaultRenderingPipeline"
import "@babylonjs/core/PostProcesses/RenderPipeline/postProcessRenderPipelineManagerSceneComponent"
import type { Settings } from "./quality"

/** Meshes that may disappear far away: props, grass, debris. Mark them once after loading. */
export const markSmall = (mesh: AbstractMesh) => {
  mesh.metadata = { ...(mesh.metadata ?? {}), small: true }
}

export class QualityApplier {
  private shadows?: ShadowGenerator
  private shadowKey = ""
  private pipeline?: DefaultRenderingPipeline
  private far = Infinity
  private tick = 0

  constructor(
    private engine: AbstractEngine,
    private scene: Scene,
    private camera: Camera,
    private sun: DirectionalLight,
    private casters: AbstractMesh[],
    private receivers: AbstractMesh[],
  ) {
    // Every 8th frame is enough for a distance test, and it costs nothing when no mesh is marked small.
    scene.onBeforeRenderObservable.add(() => {
      if (++this.tick % 8 !== 0 || this.far === Infinity) return
      const eye = this.camera.globalPosition
      for (const mesh of this.scene.meshes) {
        if (!mesh.metadata?.small) continue
        const radius = mesh.getBoundingInfo().boundingSphere.radiusWorld
        mesh.setEnabled(mesh.getAbsolutePosition().subtract(eye).length() - radius <= this.far)
      }
    })
  }

  apply(s: Settings) {
    this.engine.setHardwareScalingLevel(1 / Math.min(window.devicePixelRatio || 1, s.maxPixelRatio))
    this.engine.resize()
    this.applyShadows(s)
    this.applyBloom(s)
    this.far = s.farDraw
    // Everything marked small comes back when the new far distance holds it.
    if (this.far === Infinity) for (const m of this.scene.meshes) if (m.metadata?.small) m.setEnabled(true)
  }

  private applyShadows(s: Settings) {
    const wanted = s.shadows && s.cascades > 0
    const key = wanted ? `${s.cascades}:${s.shadowMap}` : ""
    if (key === this.shadowKey) return
    this.shadows?.dispose()
    this.shadows = undefined
    this.shadowKey = key
    if (!wanted) return
    const generator =
      s.cascades >= 2 ? new CascadedShadowGenerator(s.shadowMap, this.sun) : new ShadowGenerator(s.shadowMap, this.sun)
    if (generator instanceof CascadedShadowGenerator) {
      generator.numCascades = s.cascades
      // Cascades are cut over the camera's depth range: left at the default far plane they are far too coarse near the camera.
      generator.shadowMaxZ = Math.min(this.camera.maxZ || 100, 60)
      generator.autoCalcDepthBounds = true
      generator.stabilizeCascades = true
    }
    generator.bias = 0.005
    generator.normalBias = 0.02
    generator.usePercentageCloserFiltering = true
    for (const mesh of this.casters) generator.addShadowCaster(mesh)
    for (const mesh of this.receivers) mesh.receiveShadows = true
    this.shadows = generator
  }

  private applyBloom(s: Settings) {
    if (s.bloom && !this.pipeline) {
      const pipeline = new DefaultRenderingPipeline("quality", false, this.scene, [this.camera])
      pipeline.fxaaEnabled = false
      pipeline.bloomEnabled = true
      pipeline.bloomThreshold = 0.8
      pipeline.bloomWeight = 0.3
      this.pipeline = pipeline
    } else if (!s.bloom && this.pipeline) {
      this.pipeline.dispose()
      this.pipeline = undefined
    }
  }
}
