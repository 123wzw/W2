import { ref } from 'vue'
import type { SensorData, SerialConfig } from '../types'
import { DEFAULT_SERIAL_CONFIG } from '../types'

declare global {
  interface SerialPortInfo {
    usbVendorId?: number
    usbProductId?: number
  }

  interface SerialOptions {
    baudRate: number
    dataBits?: number
    stopBits?: number
    parity?: 'none' | 'even' | 'odd'
    flowControl?: 'none' | 'hardware'
    bufferSize?: number
  }

  interface SerialPort {
    readonly readable: ReadableStream<Uint8Array> | null
    readonly writable: WritableStream<Uint8Array> | null
    open(options: SerialOptions): Promise<void>
    close(): Promise<void>
    getInfo(): SerialPortInfo
  }

  interface Serial {
    requestPort(options?: { filters?: Array<{ usbVendorId: number; usbProductId?: number }> }): Promise<SerialPort>
    getPorts(): Promise<SerialPort[]>
  }

  interface Navigator {
    readonly serial: Serial
  }
}

export function useSerial() {
  let port: SerialPort | null = null
  let reader: ReadableStreamDefaultReader<Uint8Array> | null = null
  let writer: WritableStreamDefaultWriter<Uint8Array> | null = null
  let isReading = false
  let buffer = ''

  const isConnected = ref(false)
  const error = ref<string | null>(null)
  const isSupported = ref(false)

  if (typeof window !== 'undefined') {
    isSupported.value = 'serial' in navigator
  }

  const connect = async (config: SerialConfig = DEFAULT_SERIAL_CONFIG): Promise<void> => {
    try {
      if (!isSupported.value) {
        throw new Error('当前浏览器不支持 Web Serial API，请使用 Chrome 或 Edge 浏览器')
      }

      port = await navigator.serial.requestPort()
      await port.open({
        baudRate: config.baudRate,
        dataBits: config.dataBits,
        stopBits: config.stopBits,
        parity: config.parity,
        flowControl: config.flowControl
      })

      isConnected.value = true
      error.value = null
      console.log('串口连接成功')
    } catch (err) {
      error.value = err instanceof Error ? err.message : '连接串口失败'
      throw err
    }
  }

  const disconnect = async (): Promise<void> => {
    isReading = false

    if (reader) {
      try {
        await reader.cancel()
      } catch (e) {
        console.warn('取消读取失败:', e)
      }
      reader.releaseLock()
      reader = null
    }

    if (writer) {
      try {
        await writer.close()
      } catch (e) {
        console.warn('关闭写入失败:', e)
      }
      writer.releaseLock()
      writer = null
    }

    if (port) {
      try {
        await port.close()
      } catch (e) {
        console.warn('关闭端口失败:', e)
      }
      port = null
    }

    isConnected.value = false
    buffer = ''
    console.log('串口已断开')
  }

  const startReading = async (onData: (data: SensorData) => void): Promise<void> => {
    if (!port) {
      throw new Error('请先连接串口')
    }

    while (port.readable && isConnected.value) {
      isReading = true
      reader = port.readable.getReader()

      try {
        while (true) {
          const { value, done } = await reader.read()
          if (done) break

          if (value) {
            const text = new TextDecoder().decode(value)
            buffer += text

            const lines = buffer.split('\n')
            buffer = lines.pop() || ''

            for (const line of lines) {
              const trimmed = line.trim()
              if (!trimmed) continue

              try {
                const data = JSON.parse(trimmed) as SensorData
                if (data.temp !== undefined && data.hum !== undefined) {
                  onData(data)
                }
              } catch (e) {
                console.warn('解析数据失败:', trimmed, e)
              }
            }
          }
        }
      } catch (err) {
        console.error('读取串口数据失败:', err)
        error.value = err instanceof Error ? err.message : '读取数据失败'
      } finally {
        reader.releaseLock()
        reader = null
      }
    }

    isReading = false
  }

  const write = async (data: string): Promise<void> => {
    if (!port || !port.writable) {
      throw new Error('串口不可写')
    }

    if (!writer) {
      writer = port.writable.getWriter()
    }

    const encoder = new TextEncoder()
    await writer.write(encoder.encode(data))
  }

  return {
    isConnected,
    error,
    isSupported,
    connect,
    disconnect,
    startReading,
    write
  }
}
