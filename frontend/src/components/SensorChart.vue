<template>
  <div ref="chartRef" class="chart-container"></div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch } from 'vue'
import * as echarts from 'echarts'
import type { SensorData } from '../types'

const props = defineProps<{
  data: SensorData[]
  maxPoints?: number
}>()

const chartRef = ref<HTMLElement>()
let chart: echarts.ECharts | null = null

const maxDataPoints = () => props.maxPoints || 60

const initChart = () => {
  if (!chartRef.value) return

  chart = echarts.init(chartRef.value)

  const option: echarts.EChartsOption = {
    title: {
      text: '温湿度实时数据',
      left: 'center',
      textStyle: {
        color: '#333',
        fontSize: 18
      }
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: {
        type: 'cross'
      },
      formatter: (params: any) => {
        if (!params || params.length === 0) return ''
        const time = params[0].axisValue
        let html = `<div style="font-weight: bold; margin-bottom: 4px;">${time}</div>`
        params.forEach((item: any) => {
          html += `<div style="display: flex; align-items: center; margin: 2px 0;">
            <span style="display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: ${item.color}; margin-right: 8px;"></span>
            <span>${item.seriesName}:</span>
            <span style="margin-left: 8px; font-weight: bold;">${item.value}</span>
          </div>`
        })
        return html
      }
    },
    legend: {
      data: ['温度 (°C)', '湿度 (%)'],
      top: 30
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: 80,
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: [] as string[],
      axisLabel: {
        rotate: 45,
        fontSize: 10
      }
    },
    yAxis: [
      {
        type: 'value',
        name: '温度 (°C)',
        position: 'left',
        axisLine: {
          lineStyle: {
            color: '#ee6666'
          }
        },
        axisLabel: {
          formatter: '{value}°C'
        }
      },
      {
        type: 'value',
        name: '湿度 (%)',
        position: 'right',
        axisLine: {
          lineStyle: {
            color: '#5470c6'
          }
        },
        axisLabel: {
          formatter: '{value}%'
        }
      }
    ],
    series: [
      {
        name: '温度 (°C)',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        lineStyle: {
          color: '#ee6666',
          width: 2
        },
        itemStyle: {
          color: '#ee6666'
        },
        yAxisIndex: 0,
        data: [] as number[]
      },
      {
        name: '湿度 (%)',
        type: 'line',
        smooth: true,
        symbol: 'circle',
        symbolSize: 6,
        lineStyle: {
          color: '#5470c6',
          width: 2
        },
        itemStyle: {
          color: '#5470c6'
        },
        yAxisIndex: 1,
        data: [] as number[]
      }
    ]
  }

  chart.setOption(option)
}

const updateChart = () => {
  if (!chart) return

  const displayData = props.data.slice(-maxDataPoints())
  
  const times = displayData.map(d => {
    const date = new Date(d.timestamp)
    return `${date.getHours().toString().padStart(2, '0')}:${date.getMinutes().toString().padStart(2, '0')}:${date.getSeconds().toString().padStart(2, '0')}`
  })
  const temps = displayData.map(d => d.temp)
  const hums = displayData.map(d => d.hum)

  chart.setOption({
    xAxis: {
      data: times
    },
    series: [
      {
        data: temps
      },
      {
        data: hums
      }
    ]
  })
}

const handleResize = () => {
  chart?.resize()
}

watch(() => props.data, updateChart, { deep: true })

onMounted(() => {
  initChart()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chart?.dispose()
})
</script>

<style scoped>
.chart-container {
  width: 100%;
  height: 400px;
}
</style>
