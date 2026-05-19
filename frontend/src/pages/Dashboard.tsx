import { useEffect, useMemo, useState } from 'react'
import { Card, Col, Row, Space, Statistic, Table, Tag, Typography } from 'antd'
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

  // AIGC START
  const summaryCards = useMemo(
    () => [
      {
        key: 'models',
        title: '已接入模型',
        value: health.models_count || 0,
        prefix: <Robot style={{ color: '#58f3ff' }} />,
        valueStyle: { color: '#58f3ff' },
        className: 'metric-card metric-card--cyan',
      },
      {
        key: 'keys',
        title: '活跃 API Key',
        value: health.active_keys || 0,
        prefix: <KeyOutlined style={{ color: '#45f7a1' }} />,
        valueStyle: { color: '#45f7a1' },
        className: 'metric-card metric-card--green',
      },
      {
        key: 'requests',
        title: '总请求数',
        value: usage.total_requests || 0,
        prefix: <ThunderboltOutlined style={{ color: '#ffcf5a' }} />,
        valueStyle: { color: '#ffcf5a' },
        className: 'metric-card metric-card--amber',
      },
      {
        key: 'cost',
        title: '总费用',
        value: usage.total_cost || 0,
        precision: 4,
        suffix: 'USD',
        prefix: <DollarOutlined style={{ color: '#ff6b8a' }} />,
        valueStyle: { color: '#ff6b8a' },
        className: 'metric-card metric-card--magenta',
      },
      {
        key: 'error',
        title: '近 1 小时错误率',
        value: monitoring.error_rate || 0,
        precision: 2,
        suffix: '%',
        prefix: <AlertOutlined style={{ color: '#ff7875' }} />,
        valueStyle: { color: '#ff7875' },
        className: 'metric-card metric-card--red',
      },
      {
        key: 'latency',
        title: '近 1 小时 P99 延迟',
        value: monitoring.p99_latency_ms || 0,
        precision: 2,
        suffix: 'ms',
        prefix: <ClockCircleOutlined style={{ color: '#13c2c2' }} />,
        valueStyle: { color: '#13c2c2' },
        className: 'metric-card metric-card--teal',
      },
    ],
    [health.active_keys, health.models_count, monitoring.error_rate, monitoring.p99_latency_ms, usage.total_cost, usage.total_requests],
  )
  // AIGC END

  return (
    <div className="page-stack">
      {/* AIGC START */}
      <Card className="page-hero dashboard-hero">
        <div className="page-hero__eyebrow">MISSION CONTROL</div>
        <div className="page-hero__content">
          <div>
            <Title level={3} style={{ color: '#fff', marginBottom: 10 }}>📊 仪表盘</Title>
            <div className="page-hero__description">
              实时观察模型接入、请求负载、成本与稳定性指标，快速识别系统健康度变化。
            </div>
          </div>
          <Space wrap size={[12, 12]} className="dashboard-hero__chips">
            <Tag color="cyan">Models {health.models_count || 0}</Tag>
            <Tag color="green">Keys {health.active_keys || 0}</Tag>
            <Tag color="gold">Req {usage.total_requests || 0}</Tag>
            <Tag color="red">Error {Number(monitoring.error_rate || 0).toFixed(2)}%</Tag>
          </Space>
        </div>
      </Card>

      <Row gutter={[16, 16]}>
        {summaryCards.map((item) => (
          <Col key={item.key} xs={24} sm={12} lg={8} xl={8}>
            <Card className={item.className}>
              <Statistic
                title={<span>{item.title}</span>}
                value={item.value}
                precision={item.precision}
                suffix={item.suffix}
                prefix={item.prefix}
                valueStyle={item.valueStyle}
              />
            </Card>
          </Col>
        ))}
      </Row>
      {/* AIGC END */}

      <Card title={<span style={{ color: '#fff' }}>模型用量统计</span>} className="table-panel" style={{ marginTop: 24 }}>
        <Table columns={modelColumns} dataSource={modelUsage} rowKey="model" pagination={false} size="small" />
      </Card>
    </div>
  )
}

function Robot(props: any) {
  return <ApiOutlined {...props} />
}
