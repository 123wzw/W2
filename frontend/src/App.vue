<template>
  <div class="app">
    <header class="header">
      <h1>工业数据采集系统</h1>
      <div class="status-bar">
        <span class="status" :class="{ connected: isConnected }">
          <span class="dot"></span>
          串口: {{ isConnected ? '已连接' : '未连接' }}
        </span>
        <span class="status" :class="{ connected: wsService.isConnected.value }">
          <span class="dot"></span>
          服务器: {{ wsService.isConnected.value ? '已连接' : '未连接' }}
        </span>
      </div>
    </header>

    <main class="main">
      <section class="control-panel">
        <div class="panel-card">
          <h3>串口控制</h3>
          <div class="controls">
            <button 
              class="btn btn-primary" 
              @click="connectSerial"
              :disabled="isConnected || !isSupported"
            >
              连接串口
            </button>
            <button 
              class="btn btn-danger" 
              @click="disconnectSerial"
              :disabled="!isConnected"
            >
              断开
            </button>
            <button 
              class="btn btn-secondary" 
              @click="toggleSimulation"
              :disabled="isConnected"
            >
              {{ isSimulating ? '停止模拟' : '模拟数据' }}
            </button>
          </div>
          <div class="config">
            <label>波特率:</label>
            <input type="number" v-model.number="baudRate" :disabled="isConnected" />
          </div>
          <p v-if="error" class="error">{{ error }}</p>
          <p v-if="!isSupported" class="warning">
            当前浏览器不支持 Web Serial API，请使用 Chrome 或 Edge 浏览器
          </p>
        </div>

        <div class="panel-card">
          <h3>实时数据</h3>
          <div class="data-display">
            <div class="data-item temp">
              <span class="label">温度</span>
              <span class="value">{{ latestData?.temp?.toFixed(1) || '--' }}<small>°C</small></span>
            </div>
            <div class="data-item hum">
              <span class="label">湿度</span>
              <span class="value">{{ latestData?.hum?.toFixed(1) || '--' }}<small>%</small></span>
            </div>
          </div>
          <p class="received-count">已接收数据: {{ dataList.length }} 条</p>
        </div>
      </section>

      <section class="chart-section">
        <div class="chart-header">
          <h3>实时数据图表</h3>
          <button 
            class="btn btn-secondary" 
            @click="exportCSV" 
            :disabled="exporting"
          >
            {{ exporting ? '导出中...' : '导出 CSV' }}
          </button>
        </div>
        <SensorChart :data="dataList" :max-points="120" />
      </section>

      <section class="history-section">
        <div class="panel-card">
          <div class="history-header">
            <h3>历史数据查询 (最近1小时)</h3>
            <button class="btn btn-primary" @click="loadHistory" :disabled="loadingHistory">
              {{ loadingHistory ? '加载中...' : '刷新历史数据' }}
            </button>
          </div>
          <div v-if="historyData.length > 0" class="history-stats">
            <span>共 {{ historyData.length }} 条记录</span>
            <span>温度范围: {{ minMax.tempMin.toFixed(1) }} - {{ minMax.tempMax.toFixed(1) }} °C</span>
            <span>湿度范围: {{ minMax.humMin.toFixed(1) }} - {{ minMax.humMax.toFixed(1) }} %</span>
          </div>
          <div v-if="historyData.length === 0 && !loadingHistory" class="empty">
            暂无历史数据
          </div>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import SensorChart from './components/SensorChart.vue'
import { useSerial } from './composables/useSerial'
import { wsService, WS_TOKEN } from './services/wsService'
import type { SensorData } from './types'
import { DEFAULT_SERIAL_CONFIG } from './types'

const {
  isConnected,
  error,
  isSupported,
  connect: connectSerialPort,
  disconnect: disconnectSerialPort,
  startReading
} = useSerial()

const baudRate = ref(DEFAULT_SERIAL_CONFIG.baudRate)
const dataList = ref<SensorData[]>([])
const historyData = ref<SensorData[]>([])
const loadingHistory = ref(false)
const isSimulating = ref(false)
const exporting = ref(false)
let simulationInterval: number | null = null

const latestData = computed(() => {
  return dataList.value.length > 0 ? dataList.value[dataList.value.length - 1] : null
})

const minMax = computed(() => {
  if (historyData.value.length === 0) {
    return { tempMin: 0, tempMax: 0, humMin: 0, humMax: 0 }
  }
  const temps = historyData.value.map(d => d.temp)
  const hums = historyData.value.map(d => d.hum)
  return {
    tempMin: Math.min(...temps),
    tempMax: Math.max(...temps),
    humMin: Math.min(...hums),
    humMax: Math.max(...hums)
  }
})

const handleData = (data: SensorData) => {
  dataList.value.push(data)
  if (dataList.value.length > 1000) {
    dataList.value = dataList.value.slice(-1000)
  }
  wsService.send(data)
}

const connectSerial = async () => {
  try {
    await connectSerialPort({ ...DEFAULT_SERIAL_CONFIG, baudRate: baudRate.value })
    startReading(handleData)
    await wsService.connect(undefined, WS_TOKEN)
  } catch (err) {
    console.error('连接失败:', err)
  }
}

const disconnectSerial = async () => {
  await disconnectSerialPort()
  stopSimulation()
}

const generateSimulatedData = (): SensorData => {
  const baseTemp = 25 + Math.sin(Date.now() / 10000) * 3
  const baseHum = 60 + Math.cos(Date.now() / 15000) * 10
  return {
    temp: baseTemp + (Math.random() - 0.5) * 1,
    hum: baseHum + (Math.random() - 0.5) * 3,
    timestamp: new Date().toISOString()
  }
}

const toggleSimulation = () => {
  if (isSimulating.value) {
    stopSimulation()
  } else {
    startSimulation()
  }
}

const startSimulation = async () => {
  try {
    await wsService.connect(undefined, WS_TOKEN)
    isSimulating.value = true
    simulationInterval = window.setInterval(() => {
      const data = generateSimulatedData()
      handleData(data)
    }, 1000)
  } catch (err) {
    console.error('启动模拟失败:', err)
  }
}

const stopSimulation = () => {
  isSimulating.value = false
  if (simulationInterval) {
    clearInterval(simulationInterval)
    simulationInterval = null
  }
}

const loadHistory = async () => {
  loadingHistory.value = true
  try {
    const response = await fetch('/api/history', {
      headers: {
        'Authorization': `Bearer ${WS_TOKEN}`
      }
    })
    const data = await response.json()
    historyData.value = data.data || []
  } catch (err) {
    console.error('加载历史数据失败:', err)
  } finally {
    loadingHistory.value = false
  }
}

const exportCSV = async () => {
  exporting.value = true
  try {
    const response = await fetch('/api/export/csv?hours=1', {
      headers: {
        'Authorization': `Bearer ${WS_TOKEN}`
      }
    })

    if (!response.ok) {
      if (response.status === 404) {
        alert('暂无数据可导出')
        return
      }
      throw new Error(`导出失败: ${response.status}`)
    }

    const blob = await response.blob()
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    const disposition = response.headers.get('Content-Disposition')
    let filename = 'sensor_data.csv'
    if (disposition) {
      const match = disposition.match(/filename="?([^"]+)"?/)
      if (match) {
        filename = match[1]
      }
    }
    link.download = filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(url)
  } catch (err) {
    console.error('导出 CSV 失败:', err)
    alert('导出失败，请检查后端服务是否正常运行')
  } finally {
    exporting.value = false
  }
}

onMounted(() => {
  wsService.connect(undefined, WS_TOKEN).catch(() => {
    console.log('后端服务未启动，历史数据查询将不可用')
  })
})

onUnmounted(() => {
  stopSimulation()
  disconnectSerialPort()
  wsService.disconnect()
})
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  background: #f5f7fa;
  color: #333;
}

.app {
  min-height: 100vh;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 20px 30px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

.header h1 {
  font-size: 24px;
  font-weight: 600;
}

.status-bar {
  display: flex;
  gap: 20px;
}

.status {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  opacity: 0.9;
}

.status .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #ff6b6b;
}

.status.connected .dot {
  background: #51cf66;
  animation: pulse 2s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.main {
  padding: 30px;
  max-width: 1400px;
  margin: 0 auto;
}

.control-panel {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  margin-bottom: 20px;
}

.panel-card {
  background: white;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

.panel-card h3 {
  font-size: 16px;
  margin-bottom: 16px;
  color: #333;
}

.controls {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.btn {
  padding: 10px 20px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-primary {
  background: #667eea;
  color: white;
}

.btn-primary:hover:not(:disabled) {
  background: #5568d3;
}

.btn-danger {
  background: #ff6b6b;
  color: white;
}

.btn-danger:hover:not(:disabled) {
  background: #e55a5a;
}

.btn-secondary {
  background: #495057;
  color: white;
}

.btn-secondary:hover:not(:disabled) {
  background: #343a40;
}

.config {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.config label {
  font-size: 14px;
  color: #666;
}

.config input {
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 14px;
  width: 120px;
}

.config input:disabled {
  background: #f5f5f5;
}

.error {
  color: #ff6b6b;
  font-size: 13px;
}

.warning {
  color: #f59f00;
  font-size: 13px;
}

.data-display {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.data-item {
  text-align: center;
  padding: 20px;
  border-radius: 10px;
}

.data-item.temp {
  background: linear-gradient(135deg, #fff5f5 0%, #ffe3e3 100%);
}

.data-item.hum {
  background: linear-gradient(135deg, #e7f5ff 0%, #d0ebff 100%);
}

.data-item .label {
  display: block;
  font-size: 14px;
  color: #666;
  margin-bottom: 8px;
}

.data-item .value {
  font-size: 32px;
  font-weight: 700;
  color: #333;
}

.data-item .value small {
  font-size: 16px;
  color: #999;
  margin-left: 4px;
}

.received-count {
  margin-top: 16px;
  text-align: center;
  color: #888;
  font-size: 13px;
}

.chart-section {
  background: white;
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 20px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.chart-header h3 {
  font-size: 16px;
  margin: 0;
  color: #333;
}

.history-section {
  margin-bottom: 20px;
}

.history-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}

.history-stats {
  display: flex;
  gap: 24px;
  font-size: 14px;
  color: #666;
  flex-wrap: wrap;
}

.empty {
  text-align: center;
  color: #999;
  padding: 20px;
}

@media (max-width: 768px) {
  .control-panel {
    grid-template-columns: 1fr;
  }
  
  .header {
    flex-direction: column;
    gap: 12px;
    text-align: center;
  }
  
  .main {
    padding: 16px;
  }
}
</style>
