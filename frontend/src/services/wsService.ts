import { ref } from 'vue'
import type { SensorData } from '../types'

export const WS_TOKEN = 'your-secret-token-here'

export class WebSocketService {
  private ws: WebSocket | null = null
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 3000
  private currentUrl: string = ''

  public isConnected = ref(false)
  public error = ref<string | null>(null)

  connect(url: string = 'ws://localhost:8000/ws/data', token: string = WS_TOKEN): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        const urlWithToken = token ? `${url}?token=${encodeURIComponent(token)}` : url
        this.currentUrl = urlWithToken
        this.ws = new WebSocket(urlWithToken)

        this.ws.onopen = () => {
          console.log('WebSocket 连接成功')
          this.isConnected.value = true
          this.error.value = null
          this.reconnectAttempts = 0
          resolve()
        }

        this.ws.onmessage = (event) => {
          try {
            const data = JSON.parse(event.data)
            if (data.status === 'error' && data.message?.includes('鉴权失败')) {
              console.error('WebSocket 鉴权失败:', data.message)
              this.error.value = '鉴权失败，请检查 Token'
              this.ws?.close()
              return
            }
            console.log('收到服务器消息:', data)
          } catch (e) {
            console.warn('解析 WebSocket 消息失败:', e)
          }
        }

        this.ws.onerror = (event) => {
          console.error('WebSocket 错误:', event)
          this.error.value = 'WebSocket 连接错误'
          reject(new Error('WebSocket 连接失败'))
        }

        this.ws.onclose = (event) => {
          console.log('WebSocket 连接关闭', event.code, event.reason)
          this.isConnected.value = false
          if (event.code !== 1008) {
            this.tryReconnect()
          }
        }
      } catch (err) {
        reject(err)
      }
    })
  }

  private tryReconnect(): void {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`尝试重连 (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`)
      setTimeout(() => {
        if (this.currentUrl) {
          const baseUrl = this.currentUrl.split('?')[0]
          const tokenMatch = this.currentUrl.match(/token=([^&]+)/)
          const token = tokenMatch ? decodeURIComponent(tokenMatch[1]) : ''
          this.connect(baseUrl, token).catch(() => {
            console.warn('重连失败')
          })
        }
      }, this.reconnectDelay)
    }
  }

  send(data: SensorData): boolean {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      console.warn('WebSocket 未连接，无法发送数据')
      return false
    }

    try {
      this.ws.send(JSON.stringify(data))
      return true
    } catch (err) {
      console.error('发送数据失败:', err)
      return false
    }
  }

  disconnect(): void {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
    this.isConnected.value = false
  }
}

export const wsService = new WebSocketService()
