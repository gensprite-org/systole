// The page's half of `bgpu` for browsers: it makes what the program asks for and keeps it under a number.
// The other half is web/bgpu/lib.blood, which says what each function means.

const text = new TextDecoder()
// What the numbers in a list of commands mean. They are those of web/bgpu/commands.blood.
const [RENDER_PASS, COMPUTE_PASS, END, PIPELINE, BIND_GROUP, VERTEX_BUFFER, INDEX_BUFFER, VIEWPORT, SCISSOR, DRAW, DRAW_INDEXED, DISPATCH, COPY_BUFFER] = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
const THE_REST = 0xffffffff

// Opens the graphics card. Fails with an Error whose text is for the player.
export async function openGpu() {
  if (!navigator.gpu) throw new Error('This browser has no WebGPU, or the page did not come over https.')
  const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' })
  if (!adapter) throw new Error('The browser found no graphics card that it can use.')
  return { device: await adapter.requestDevice(), isSlow: adapter.info?.isFallbackAdapter === true || adapter.info?.architecture === 'swiftshader' }
}

// The functions that the program imports. `memory` gives the program's memory, which moves when it grows.
export function gpuImports({ device, isSlow }, context, memory) {
  const things = new Map()
  let last = 0
  const keep = thing => { things.set(++last, thing); return last }
  const get = id => {
    const thing = things.get(id >>> 0)
    if (!thing) throw new Error(`the program used thing ${id >>> 0} of the graphics card, which is gone`)
    return thing
  }
  const bytes = (at, n) => new Uint8Array(memory().buffer, at >>> 0, n >>> 0)
  const json = (at, n) => JSON.parse(text.decode(bytes(at, n)))
  const stage = s => ({ ...s, module: get(s.module) })
  const layout = id => id ? get(id) : 'auto'
  const format = navigator.gpu.getPreferredCanvasFormat()
  context.configure({ device, format, viewFormats: [`${format}-srgb`], alphaMode: 'opaque' })

  return {
    gpu_create_buffer(size, usage, at, n) {
      const buffer = device.createBuffer({ size: size >>> 0, usage: usage >>> 0, mappedAtCreation: n > 0 })
      if (n > 0) { new Uint8Array(buffer.getMappedRange()).set(bytes(at, n)); buffer.unmap() }
      return keep(buffer)
    },
    gpu_create_texture: (at, n) => keep(device.createTexture(json(at, n))),
    gpu_create_view: (id, at, n) => keep(get(id).createView(json(at, n))),
    gpu_create_sampler: (at, n) => keep(device.createSampler(json(at, n))),
    gpu_create_shader_module: (at, n) => keep(device.createShaderModule({ code: text.decode(bytes(at, n)) })),
    gpu_create_bind_group_layout: (at, n) => keep(device.createBindGroupLayout(json(at, n))),
    gpu_create_pipeline_layout: (at, n) => keep(device.createPipelineLayout({ bindGroupLayouts: json(at, n).map(id => id ? get(id) : null) })),
    gpu_create_bind_group(at, n) {
      const what = json(at, n)
      const entries = what.entries.map(e => ({ binding: e.binding, resource: e.buffer ? { buffer: get(e.buffer), offset: e.offset, size: e.size } : get(e.resource) }))
      return keep(device.createBindGroup({ layout: get(what.layout), entries }))
    },
    gpu_create_render_pipeline(at, n) {
      const what = json(at, n)
      return keep(device.createRenderPipeline({ ...what, layout: layout(what.layout), vertex: stage(what.vertex), fragment: what.fragment && stage(what.fragment) }))
    },
    gpu_create_compute_pipeline(at, n) {
      const what = json(at, n)
      return keep(device.createComputePipeline({ layout: layout(what.layout), compute: stage(what.compute) }))
    },
    gpu_write_buffer: (id, offset, at, n) => device.queue.writeBuffer(get(id), offset >>> 0, bytes(at, n)),
    gpu_write_texture(whatAt, whatN, at, n) {
      const what = json(whatAt, whatN)
      device.queue.writeTexture({ texture: get(what.texture), mipLevel: what.mipLevel, origin: what.origin }, bytes(at, n), what.layout, what.size)
    },
    gpu_finish: (at, n) => keep(encode(device, get, new Uint32Array(memory().buffer, at >>> 0, n >>> 0))),
    gpu_submit(at, n) {
      const ids = [...new Uint32Array(memory().buffer, at >>> 0, n >>> 0)]
      device.queue.submit(ids.map(get))
      for (const id of ids) things.delete(id)
    },
    // What is still in use stays, so nothing is destroyed here. The browser frees the rest.
    gpu_drop(id) { things.delete(id >>> 0) },
    gpu_canvas(at) {
      const texture = context.getCurrentTexture()
      new Uint32Array(memory().buffer, at >>> 0, 3).set([texture.width, texture.height, format.startsWith('bgra') ? 1 : 0])
      return keep(texture)
    },
    gpu_is_slow: () => isSlow ? 1 : 0,
  }
}

// Turns a list of commands into a command buffer.
function encode(device, get, words) {
  const floats = new Float32Array(words.buffer, words.byteOffset, words.length)
  const encoder = device.createCommandEncoder()
  let pass, i = 0
  const next = () => words[i++]
  const float = () => floats[i++]
  const size = () => { const n = next(); return n === THE_REST ? undefined : n }
  while (i < words.length) {
    const command = next()
    switch (command) {
      case RENDER_PASS: {
        const colorAttachments = Array.from({ length: next() }, () => {
          const [view, resolve, clears, kept] = [next(), next(), next(), next()]
          const clearValue = [float(), float(), float(), float()]
          return view ? { view: get(view), resolveTarget: resolve ? get(resolve) : undefined, loadOp: clears ? 'clear' : 'load', storeOp: kept ? 'store' : 'discard', clearValue } : null
        })
        const [view, writes, clears, kept, depthClearValue] = [next(), next(), next(), next(), float()]
        const ops = writes ? { depthLoadOp: clears ? 'clear' : 'load', depthStoreOp: kept ? 'store' : 'discard', depthClearValue } : { depthReadOnly: true }
        pass = encoder.beginRenderPass({ colorAttachments, depthStencilAttachment: view ? { view: get(view), ...ops } : undefined })
        break
      }
      case COMPUTE_PASS: pass = encoder.beginComputePass(); break
      case END: pass.end(); break
      case PIPELINE: pass.setPipeline(get(next())); break
      case BIND_GROUP: {
        const [index, group, n] = [next(), next(), next()]
        pass.setBindGroup(index, get(group), Array.from({ length: n }, next))
        break
      }
      case VERTEX_BUFFER: pass.setVertexBuffer(next(), get(next()), next(), size()); break
      case INDEX_BUFFER: pass.setIndexBuffer(get(next()), next() ? 'uint32' : 'uint16', next(), size()); break
      case VIEWPORT: pass.setViewport(float(), float(), float(), float(), float(), float()); break
      case SCISSOR: pass.setScissorRect(next(), next(), next(), next()); break
      case DRAW: pass.draw(next(), next(), next(), next()); break
      case DRAW_INDEXED: pass.drawIndexed(next(), next(), next(), next() | 0, next()); break
      case DISPATCH: pass.dispatchWorkgroups(next(), next(), next()); break
      case COPY_BUFFER: encoder.copyBufferToBuffer(get(next()), next(), get(next()), next(), next()); break
      default: throw new Error(`the program sent the graphics card command ${command}, which gpu.js doesn't know`)
    }
  }
  return encoder.finish()
}
