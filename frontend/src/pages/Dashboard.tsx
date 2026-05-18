import { useEffect, useState } from 'react'
import { Card, Col, Row, Statistic, Table, Tag, Typography } from 'antd'
import {
  ApiOutlined,
  KeyOutlined,
  DollarOutlined,
  ThunderboltOutlined,
  AlertOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons'
import { getHealth, getMonitoringStats, getUsage, getUsageByModel } from '../api'

const { Title } = Typography

export default function Dashboard() {
  const [health, setHealth] = useState<any>({})
  const [usage, setUsage] = useState<any>({})
  const [modelUsage, setModelUsage] = useState<any[]>([])
  // AIGC START
  const [monitoring, setMonitoring] = useState<any>({})
  // AIGC END

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      // AIGC START
      const [h, u, m, stats] = await Promise.all([getHealth(), getUsage(), getUsageByModel(), getMonitoringStats()])
      // AIGC END
      setHealth(h.data)
      setUsage(u.data)
      setModelUsage(m.data)
      // AIGC START
      setMonitoring(stats.data.summary)
      // AIGC END
    } catch (e) {
      console.error(e)
    }
  }

  const modelColumns = [
    { title: '模型', dataIndex: 'model', key: 'model' },
    { title: '厂商', dataIndex: 'provider', key: 'provider' },
    { title: '输入 Token', dataIndex: 'input_tokens', key: 'input_tokens', render: (v: number) => v.toLocaleString() },
    { title: '输出 Token', dataIndex: 'output_tokens', key: 'output_tokens', render: (v: number) => v.toLocaleString() },
    { title: '费用 ($)', dataIndex: 'cost', key: 'cost', render: (v: number) => `$${v.toFixed(4)}` },
    { title: '请求数', dataIndex: 'requests', key: 'requests' },
  ]

  return (
    <div>
      <Title level={3} style={{ color: '#fff', marginBottom: 24 }}>📊 仪表盘</Title>

      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>已接入模型</span>}
              value={health.models_count || 0}
              prefix={<Robot style={{ color: '#1677ff' }} />}
              valueStyle={{ color: '#1677ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>活跃 API Key</span>}
              value={health.active_keys || 0}
              prefix={<KeyOutlined style={{ color: '#52c41a' }} />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>总请求数</span>}
              value={usage.total_requests || 0}
              prefix={<ThunderboltOutlined style={{ color: '#faad14' }} />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>总费用</span>}
              value={usage.total_cost || 0}
              precision={4}
              prefix={<DollarOutlined style={{ color: '#ff4d4f' }} />}
              suffix="USD"
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
        {/* AIGC START */}
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>近 1 小时错误率</span>}
              value={monitoring.error_rate || 0}
              precision={2}
              suffix="%"
              prefix={<AlertOutlined style={{ color: '#ff7875' }} />}
              valueStyle={{ color: '#ff7875' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>近 1 小时 P99 延迟</span>}
              value={monitoring.p99_latency_ms || 0}
              precision={2}
              suffix="ms"
              prefix={<ClockCircleOutlined style={{ color: '#13c2c2' }} />}
              valueStyle={{ color: '#13c2c2' }}
            />
          </Card>
        </Col>
        {/* AIGC END */}
      </Row>

      <Card
        title={<span style={{ color: '#fff' }}>模型用量统计</span>}
        style={{ marginTop: 24, background: '#16213e', border: '1px solid #1a3a5c' }}
      >
        <Table
          columns={modelColumns}
          dataSource={modelUsage}
          rowKey="model"
          pagination={false}
          size="small"
        />
      </Card>
    </div>
  )
}

function Robot(props: any) {
  return <ApiOutlined {...props} />
}
