class PcmPlayerProcessor extends AudioWorkletProcessor {
  constructor(options) {
    super()
    this.queue = []
    this.waterline = options.processorOptions?.waterlineSamples ?? 2400
    this.buffering = true
    this.queuedSamples = 0
    this.port.onmessage = (e) => {
      const msg = e.data
      if (msg.type === 'push' && msg.samples) {
        this.queue.push(msg.samples)
        this.queuedSamples += msg.samples.length
        if (this.buffering && this.queuedSamples >= this.waterline) {
          this.buffering = false
          this.port.postMessage({ type: 'started' })
        }
      } else if (msg.type === 'eos') {
        this.eos = true
      } else if (msg.type === 'clear') {
        this.queue = []
        this.queuedSamples = 0
        this.buffering = true
        this.eos = false
      }
    }
    this.eos = false
  }

  process(_inputs, outputs) {
    const out = outputs[0][0]
    if (!out) return true
    out.fill(0)
    if (this.buffering) return true
    let offset = 0
    while (offset < out.length && this.queue.length) {
      const chunk = this.queue[0]
      const need = out.length - offset
      if (chunk.length <= need) {
        out.set(chunk, offset)
        offset += chunk.length
        this.queue.shift()
        this.queuedSamples -= chunk.length
      } else {
        out.set(chunk.subarray(0, need), offset)
        this.queue[0] = chunk.subarray(need)
        this.queuedSamples -= need
        offset = out.length
      }
    }
    if (this.eos && this.queue.length === 0 && offset === 0) {
      this.port.postMessage({ type: 'finished' })
      return false
    }
    return true
  }
}

registerProcessor('pcm-player', PcmPlayerProcessor)