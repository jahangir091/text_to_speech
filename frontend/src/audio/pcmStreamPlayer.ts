const SAMPLE_RATE = 24_000

export type PcmPlayer = {
  enqueue: (pcm: Uint8Array) => void
  markStreamEnd: () => void
  clear: () => void
  onStarted: (cb: () => void) => void
  onFinished: (cb: () => void) => void
  pause: () => void
  resume: () => void
  close: () => void
}

export async function createPcmStreamPlayer(prebufferMs = 300): Promise<PcmPlayer> {
  const waterlineSamples = Math.max(1, Math.round((SAMPLE_RATE * prebufferMs) / 1000))
  const Ctx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
  const context = new Ctx({ sampleRate: SAMPLE_RATE })
  if (context.state === 'suspended') await context.resume()

  await context.audioWorklet.addModule('/pcm-player.worklet.js')
  const node = new AudioWorkletNode(context, 'pcm-player', {
    numberOfInputs: 0,
    numberOfOutputs: 1,
    outputChannelCount: [1],
    processorOptions: { waterlineSamples },
  })
  node.connect(context.destination)

  let remainder: Uint8Array | null = null
  let startedCbs: (() => void)[] = []
  let finishedCbs: (() => void)[] = []

  node.port.onmessage = (e: MessageEvent<{ type: string }>) => {
    if (e.data.type === 'started') {
      const cbs = startedCbs
      startedCbs = []
      cbs.forEach((cb) => cb())
    }
    if (e.data.type === 'finished') {
      const cbs = finishedCbs
      finishedCbs = []
      cbs.forEach((cb) => cb())
    }
  }

  const pcm16ToFloat32 = (data: Uint8Array): Float32Array => {
    const samples = new Float32Array(data.length / 2)
    const view = new DataView(data.buffer, data.byteOffset, data.byteLength)
    for (let i = 0; i < samples.length; i++) {
      samples[i] = view.getInt16(i * 2, true) / 32768
    }
    return samples
  }

  return {
    enqueue(pcm: Uint8Array) {
      let data = pcm
      if (remainder) {
        const merged = new Uint8Array(remainder.length + pcm.length)
        merged.set(remainder)
        merged.set(pcm, remainder.length)
        data = merged
        remainder = null
      }
      if (data.length % 2 !== 0) {
        remainder = data.subarray(data.length - 1)
        data = data.subarray(0, data.length - 1)
      }
      if (data.length === 0) return
      const samples = pcm16ToFloat32(data)
      node.port.postMessage({ type: 'push', samples }, [samples.buffer])
    },
    markStreamEnd() {
      node.port.postMessage({ type: 'eos' })
    },
    clear() {
      remainder = null
      startedCbs = []
      finishedCbs = []
      node.port.postMessage({ type: 'clear' })
    },
    onStarted(cb) {
      startedCbs.push(cb)
    },
    onFinished(cb) {
      finishedCbs.push(cb)
    },
    pause() {
      void context.suspend()
    },
    resume() {
      void context.resume()
    },
    close() {
      node.disconnect()
      void context.close()
    },
  }
}

/** Read streaming response: skip WAV header if format is wav */
export async function readStreamBody(
  res: Response,
  format: 'pcm' | 'wav',
  onChunk: (chunk: Uint8Array) => void,
  signal?: AbortSignal,
): Promise<Uint8Array[]> {
  const reader = res.body!.getReader()
  const stored: Uint8Array[] = []
  let headerSkipped = format !== 'wav'
  let headerBuf = new Uint8Array(0)

  while (true) {
    if (signal?.aborted) {
      await reader.cancel()
      break
    }
    const { done, value } = await reader.read()
    if (done) break
    if (!value?.byteLength) continue

    let chunk = value
    if (!headerSkipped) {
      const merged = new Uint8Array(headerBuf.length + chunk.length)
      merged.set(headerBuf)
      merged.set(chunk, headerBuf.length)
      if (merged.length < 44) {
        headerBuf = merged
        continue
      }
      chunk = merged.subarray(44)
      headerSkipped = true
    }
    if (chunk.length) {
      stored.push(chunk)
      onChunk(chunk)
    }
  }
  return stored
}