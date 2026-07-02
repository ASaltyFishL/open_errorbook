<template>
  <div class="knowledge-graph-page">
    <el-card class="graph-card">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <h2>
              <el-icon><Share /></el-icon>
              知识图谱
            </h2>
            <el-tag type="info">力导向图可视化</el-tag>
          </div>
          <div class="header-actions">
            <el-button @click="refreshGraph" :loading="loading">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>

      <!-- 图谱视图 -->
      <div class="graph-container">
        <!-- 数据不足提示 -->
        <el-alert
          v-if="graphHint"
          :title="graphHint"
          type="info"
          show-icon
          :closable="false"
          class="graph-hint"
        />
        <!-- 图例 -->
        <div class="legend-box">
          <div class="legend-title">图例说明</div>
          <div class="legend-section">
            <div class="legend-subtitle">节点类型</div>
            <div class="legend-item">
              <div class="legend-color" style="background: #3B82F6;"></div>
              <span>知识点</span>
            </div>
            <div class="legend-item">
              <div class="legend-color" style="background: #0EA5E9;"></div>
              <span>题型</span>
            </div>
            <div class="legend-item">
              <div class="legend-color" style="background: #F97316;"></div>
              <span>错因</span>
            </div>
          </div>
          <div class="legend-section">
            <div class="legend-subtitle">掌握程度</div>
            <div class="legend-item">
              <div class="legend-color" style="background: #F56C6C;"></div>
              <span>陌生</span>
            </div>
            <div class="legend-item">
              <div class="legend-color" style="background: #E6A23C;"></div>
              <span>熟悉</span>
            </div>
            <div class="legend-item">
              <div class="legend-color" style="background: #67C23A;"></div>
              <span>掌握</span>
            </div>
          </div>
          <div class="legend-tips">
            <el-icon><InfoFilled /></el-icon>
            <span>节点越大错题越多，点击查看详情</span>
          </div>
        </div>

        <!-- ECharts 图表容器 -->
        <div ref="chartRef" class="chart-container" v-loading="loading"></div>

        <!-- 节点详情弹窗 -->
        <el-dialog v-model="nodeDetailVisible" :title="selectedNode?.name" width="400px">
          <div class="node-detail" v-if="selectedNode">
            <el-descriptions :column="1" border>
              <el-descriptions-item label="知识点名称">
                {{ selectedNode.name }}
              </el-descriptions-item>
              <el-descriptions-item label="类型">
                <el-tag :type="getTagTypeStyle(selectedNode.tagType)">
                  {{ getTagTypeName(selectedNode.tagType) }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="关联错题数">
                {{ selectedNode.mistakeCount }} 题
              </el-descriptions-item>
              <el-descriptions-item label="掌握程度">
                <el-tag :type="getMasteryStyle(selectedNode.masteryLevel)">
                  {{ selectedNode.masteryLevel }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="掌握分数">
                <el-progress 
                  :percentage="Math.round((selectedNode.masteryScore || 0) * 100)" 
                  :color="getMasteryColor(selectedNode.masteryScore)"
                />
              </el-descriptions-item>
              <el-descriptions-item label="复习次数">
                {{ selectedNode.reviewCount }} 次
              </el-descriptions-item>
            </el-descriptions>
          </div>
          <template #footer>
            <el-button @click="nodeDetailVisible = false">关闭</el-button>
            <el-button type="primary" @click="goToPractice(selectedNode)">
              开始练习
            </el-button>
          </template>
        </el-dialog>
      </div>

    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { graphApi } from '@/api'
import { 
  Share, Connection, Refresh, InfoFilled
} from '@element-plus/icons-vue'

const router = useRouter()
const chartRef = ref(null)
const loading = ref(false)
const nodeDetailVisible = ref(false)
const selectedNode = ref(null)

let chartInstance = null

// 图谱数据
const graphData = ref({ nodes: [], links: [], categories: [] })
const graphHint = ref(null)
const isPreset = ref(false)

// 标签类型映射
const tagTypeNames = {
  'knowledge_point': '知识点',
  'question_type': '题型',
  'error_reason': '错因',
  'custom': '自定义'
}

const getTagTypeName = (type) => tagTypeNames[type] || type || '未分类'

const getMasteryStyle = (level) => {
  const map = {
    '陌生': 'danger',
    '熟悉': 'warning',
    '掌握': 'success'
  }
  return map[level] || 'info'
}

const getMasteryColor = (score) => {
  if (score >= 0.8) return '#67C23A'
  if (score >= 0.4) return '#E6A23C'
  return '#F56C6C'
}

// 加载知识图谱数据
const loadGraphData = async () => {
  loading.value = true
  try {
    const res = await graphApi.getData()
    if (res && res.success) {
      graphData.value = res.graph
      graphHint.value = res.graph.hint || null
      isPreset.value = res.graph.is_preset || false
      await nextTick()
      renderChart()
    }
  } catch (error) {
    console.error('加载知识图谱失败:', error)
  } finally {
    loading.value = false
  }
}

// 渲染力导向图
const renderChart = () => {
  if (!chartRef.value) return
  
  if (chartInstance) {
    chartInstance.dispose()
  }
  
  chartInstance = echarts.init(chartRef.value)
  
  const option = {
    title: {
      text: '',
      left: 'center',
      top: 10
    },
    tooltip: {
      trigger: 'item',
      backgroundColor: 'rgba(255,255,255,0.95)',
      borderColor: '#e0e0e0',
      borderWidth: 1,
      textStyle: { color: '#333', fontSize: 13 },
      formatter: (params) => {
        if (params.dataType === 'node') {
          const data = params.data
          if (data.tagId) {
            const pct = Math.round((data.masteryScore || 0) * 100)
            const masteryColor = data.masteryLevel === '掌握' ? '#67C23A' : data.masteryLevel === '熟悉' ? '#E6A23C' : '#F56C6C'
            return `
              <div style="padding:6px 2px">
                <b style="font-size:14px">${data.name}</b><br/>
                <span style="color:#888">类型：${getTagTypeName(data.tagType)}</span><br/>
                错题数：<b>${data.mistakeCount || 0}</b> 题<br/>
                掌握程度：<b style="color:${masteryColor}">${data.masteryLevel || '陌生'}</b>（${pct}%）
              </div>
            `
          }
          return `<b>${data.name}</b>`
        }
        return ''
      }
    },
    legend: { show: false },
    animationDurationUpdate: 1200,
    animationEasingUpdate: 'quinticInOut',
    series: [{
      type: 'graph',
      layout: 'force',
      data: graphData.value.nodes,
      links: graphData.value.links,
      categories: graphData.value.categories,
      roam: true,
      draggable: true,
      zoom: 0.9,
      scaleLimit: { min: 0.3, max: 3 },
      label: {
        show: true,
        position: 'right',
        formatter: (params) => {
          const name = params.data.name
          return name.length > 8 ? name.substring(0, 8) + '…' : name
        },
        fontSize: 11,
        color: '#555',
        textBorderColor: 'rgba(255,255,255,0.8)',
        textBorderWidth: 2
      },
      force: {
        repulsion: [350, 650],
        edgeLength: [80, 220],
        gravity: 0.05,
        friction: 0.55,
        layoutAnimation: true
      },
      emphasis: {
        focus: 'adjacency',
        scale: 1.2,
        label: { fontSize: 14, fontWeight: 'bold' },
        lineStyle: { width: 3.5, opacity: 1 }
      },
      lineStyle: {
        color: 'source',
        curveness: 0.3,
        opacity: 0.5
      }
    }]
  }
  
  chartInstance.setOption(option)
  
  // 点击节点事件
  chartInstance.on('click', (params) => {
    if (params.dataType === 'node' && params.data.tagId) {
      selectedNode.value = params.data
      nodeDetailVisible.value = true
    }
  })
}

// 刷新图谱
const refreshGraph = () => {
  loadGraphData()
}

// 跳转练习页面
const goToPractice = (node) => {
  nodeDetailVisible.value = false
  router.push('/practice')
}

// 窗口大小变化时重新渲染
const handleResize = () => {
  chartInstance?.resize()
}

onMounted(() => {
  loadGraphData()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  chartInstance?.dispose()
})
</script>

<style scoped>
.knowledge-graph-page {
  padding: 0;
}

.graph-card {
  min-height: calc(100vh - 140px);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-left h2 {
  margin: 0;
  font-size: 18px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-actions {
  display: flex;
  gap: 12px;
}

/* 图谱容器 */
.graph-container {
  position: relative;
  height: calc(100vh - 240px);
  min-height: 500px;
}

.graph-hint {
  position: absolute;
  top: 10px;
  right: 10px;
  z-index: 10;
  max-width: 300px;
}

.chart-container {
  width: 100%;
  height: 100%;
}

/* 图例 */
.legend-box {
  position: absolute;
  top: 10px;
  left: 10px;
  background: rgba(255, 255, 255, 0.95);
  padding: 12px 16px;
  border-radius: 8px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  z-index: 10;
  font-size: 12px;
}

.legend-title {
  font-weight: 600;
  margin-bottom: 10px;
  color: #303133;
}

.legend-section {
  margin-bottom: 12px;
}

.legend-subtitle {
  font-size: 11px;
  color: #909399;
  margin-bottom: 6px;
}

.legend-item {
  display: flex;
  align-items: center;
  margin: 4px 0;
}

.legend-color {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  margin-right: 8px;
}

.legend-tips {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #909399;
  font-size: 11px;
  padding-top: 8px;
  border-top: 1px solid #ebeef5;
}

/* 节点详情 */
.node-detail {
  padding: 8px 0;
}

/* 响应式 */
@media (max-width: 768px) {
  .header-actions {
    flex-direction: column;
    gap: 8px;
  }
  
  .legend-box {
    position: static;
    margin-bottom: 16px;
  }
  
  .graph-container {
    height: 400px;
    min-height: 400px;
  }
}
</style>
