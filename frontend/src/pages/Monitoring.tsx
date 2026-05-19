// AIGC START
import { useEffect, useMemo, useState } from 'react'
import { Button, Card, Col, Progress, Row, Segmented, Space, Statistic, Table, Tag, Typography, message } from 'antd'
import { CheckCircleOutlined, ClockCircleOutlined, ReloadOutlined, WarningOutlined } from '@ant-design/icons'
import { getMonitoringStats } from '../api'

const { Title, Text } = Typography

type MonitoringStats = {
  summary: {
    window_minutes: number
    total_requests: number
    success_requests: number
    error_requests: number
    error_rate: number
    qps: number
    p50_latency_ms: number
    p90_latency_ms: number
    p99_latency_ms: number
    avg_latency_ms: number
  }
  availability: Array<{
    model: string
    provider: string
    requests: number
    success_rate: number
    avg_latency_ms: number
  }>
  trends: Array<{
    time: string
    requests: number
    errors: number
    avg_latency_ms: number
  }>
}

const windowOptions = [
  { label: '近 1 小时', value: 60 },
  { label: '近 6 小时', value: 360 },
  { label: '近 24 小时', value: 1440 },
]

export default function Monitoring() {
  const [windowMinutes, setWindowMinutes] = useState<number>(60)
  const [loading, setLoading] = useState(false)
  const [stats, setStats] = useState<MonitoringStats | null>(null)

  const loadStats = async (nextWindow = windowMinutes) => {
    setLoading(true)
    try {
      const res = await getMonitoringStats({
        window_minutes: nextWindow,
        trend_points: nextWindow === 60 ? 12 : 24,
      })
      setStats(res.data)
    } catch (error) {
      message.error('加载监控数据失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadStats(windowMinutes)
  }, [windowMinutes])

  const summary = stats?.summary

  const availabilityColumns = useMemo(
    () => [
      { title: '模型', dataIndex: 'model', key: 'model', render: (value: string) => <code>{value}</code> },
      { title: '厂商', dataIndex: 'provider', key: 'provider' },
      { title: '请求数', dataIndex: 'requests', key: 'requests' },
      {
        title: '成功率',
        dataIndex: 'success_rate',
        key: 'success_rate',
        render: (value: number) => <Progress percent={value} size="small" strokeColor={value >= 99 ? '#52c41a' : '#faad14'} />,
      },
      {
        title: '平均延迟',
        dataIndex: 'avg_latency_ms',
        key: 'avg_latency_ms',
        render: (value: number) => `${value.toFixed(2)} ms`,
      },
    ],
    [],
  )

  const trendColumns = useMemo(
    () => [
      {
        title: '时间',
        dataIndex: 'time',
        key: 'time',
        render: (value: string) => new Date(value).toLocaleString(),
      },
      { title: '请求数', dataIndex: 'requests', key: 'requests' },
      { title: '错误数', dataIndex: 'errors', key: 'errors' },
      {
        title: '平均延迟',
        dataIndex: 'avg_latency_ms',
        key: 'avg_latency_ms',
        render: (value: number) => `${value.toFixed(2)} ms`,
      },
    ],
    [],
  )

  return (
    <Space direction="vertical" size="large" style={{ display: 'flex' }}>
      {/* AIGC START */}
      <Card className="page-hero">
        <div className="page-hero__eyebrow">OBSERVABILITY GRID</div>
        <div className="page-hero__content">
          <div>
            <Title level={3} style={{ color: '#fff', margin: 0 }}>
              监控告警
            </Title>
            <div className="page-hero__description" style={{ marginTop: 8 }}>
              查看请求量、延迟、错误率和模型可用性，快速定位风险窗口和异常波动。
            </div>
          </div>
          <Space wrap size={[12, 12]}>
            <Tag color="cyan">窗口 {summary?.window_minutes || windowMinutes} min</Tag>
            <Tag color="green">成功 {summary?.success_requests || 0}</Tag>
            <Tag color="red">错误 {summary?.error_requests || 0}</Tag>
          </Space>
        </div>
      </Card>

      <Card className="control-panel">
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
          <Text type="secondary">选择时间窗口并刷新监控快照</Text>
          <Space wrap>
            <Segmented options={windowOptions} value={windowMinutes} onChange={(value) => setWindowMinutes(value as number)} />
            <Button icon={<ReloadOutlined />} onClick={() => loadStats()} loading={loading}>
              刷新
            </Button>
          </Space>
        </div>
      </Card>
      {/* AIGC END */}

      <Row gutter={[16, 16]}>
        <Col xs={24} md={12} xl={6}>
          <Card loading={loading} className="metric-card metric-card--cyan">
            <Statistic
              title={<span>请求总量</span>}
              value={summary?.total_requests || 0}
              prefix={<CheckCircleOutlined style={{ color: '#1677ff' }} />}
              valueStyle={{ color: '#1677ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} md={12} xl={6}>
          <Card loading={loading} className="metric-card metric-card--red">
            <Statistic
              title={<span>错误率</span>}
              value={summary?.error_rate || 0}
              precision={2}
              suffix="%"
              prefix={<WarningOutlined style={{ color: '#ff7875' }} />}
              valueStyle={{ color: '#ff7875' }}
            />
          </Card>
        </Col>
        <Col xs={24} md={12} xl={6}>
          <Card loading={loading} className="metric-card metric-card--green">
            <Statistic
              title={<span>平均 QPS</span>}
              value={summary?.qps || 0}
              precision={4}
              prefix={<ClockCircleOutlined style={{ color: '#52c41a' }} />}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} md={12} xl={6}>
          <Card loading={loading} className="metric-card metric-card--amber">
            <Statistic
              title={<span>P99 延迟</span>}
              value={summary?.p99_latency_ms || 0}
              precision={2}
              suffix="ms"
              prefix={<ClockCircleOutlined style={{ color: '#faad14' }} />}
              valueStyle={{ color: '#faad14' }}
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]}>
        <Col xs={24} xl={10}>
          <Card
            title={<span style={{ color: '#fff' }}>延迟分位</span>}
            loading={loading}
            className="control-panel"
            style={{ height: '100%' }}
          >
            <Space direction="vertical" size="middle" style={{ display: 'flex' }}>
              <Statistic title="P50" value={summary?.p50_latency_ms || 0} precision={2} suffix="ms" />
              <Statistic title="P90" value={summary?.p90_latency_ms || 0} precision={2} suffix="ms" />
              <Statistic title="平均延迟" value={summary?.avg_latency_ms || 0} precision={2} suffix="ms" />
            </Space>
          </Card>
        </Col>
        <Col xs={24} xl={14}>
          <Card
            title={<span style={{ color: '#fff' }}>模型可用性</span>}
            loading={loading}
            className="table-panel"
          >
            <Table
              rowKey={(record) => `${record.model}-${record.provider}`}
              columns={availabilityColumns}
              dataSource={stats?.availability || []}
              pagination={false}
              size="small"
            />
          </Card>
        </Col>
      </Row>

      <Card
        title={<span style={{ color: '#fff' }}>近 24 小时趋势</span>}
        loading={loading}
        className="table-panel"
      >
        <Table rowKey="time" columns={trendColumns} dataSource={stats?.trends || []} pagination={false} size="small" />
      </Card>
    </Space>
  )
}
// AIGC END
