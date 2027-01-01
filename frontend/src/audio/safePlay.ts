/** Play media without surfacing benign AbortError (interrupt / src change). */
export async function safePlay(el: HTMLAudioElement): Promise<void> {
  try {
    await el.play()
  } catch (e) {
    if ((e as Error).name !== 'AbortError' && (e as Error).name !== 'NotAllowedError') {
      throw e
    }
  }
}