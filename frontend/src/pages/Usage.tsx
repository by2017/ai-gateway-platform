import { useEffect, useMemo, useState } from 'react'
import { Card, Col, Row, Space, Statistic, Table, Tag, Typography } from 'antd'
import { DollarOutlined } from '@ant-design/icons'
import { getUsage, getDailyUsage, getUsageByModel } from '../api'

const { Title } = Typography

export default function Usage() {
  const [usage, setUsage] = useState<any>({})
  const [daily, setDaily] = useState<any[]>([])
  const [byModel, setByModel] = useState<any[]>([])

  useEffect(() => { loadData() }, [])

  const loadData = async () => {
    try {
      const [u, d, m] = await Promise.all([getUsage(), getDailyUsage(), getUsageByModel()])
      setUsage(u.data)
      setDaily(d.data)
      setByModel(m.data)
    } catch (e) {
      console.error(e)
    }
  }

  const dailyColumns = [
    { title: '日期', dataIndex: 'date', key: 'date' },
    { title: '输入 Token', dataIndex: 'input_tokens', key: 'input_tokens', render: (v: number) => v.toLocaleString() },
    { title: '输出 Token', dataIndex: 'output_tokens', key: 'output_tokens', render: (v: number) => v.toLocaleString() },
    { title: '费用 ($)', dataIndex: 'cost', key: 'cost', render: (v: number) => `$${v.toFixed(4)}` },
    { title: '请求数', dataIndex: 'requests', key: 'requests' },
  ]

  const modelColumns = [
    { title: '模型', dataIndex: 'model', key: 'model', render: (t: string) => <code>{t}</code> },
    { title: '厂商', dataIndex: 'provider', key: 'provider' },
    { title: '输入 Token', dataIndex: 'input_tokens', key: 'input_tokens', render: (v: number) => v.toLocaleString() },
    { title: '输出 Token', dataIndex: 'output_tokens', key: 'output_tokens', render: (v: number) => v.toLocaleString() },
    { title: '费用 ($)', dataIndex: 'cost', key: 'cost', render: (v: number) => `$${v.toFixed(4)}` },
    { title: '请求数', dataIndex: 'requests', key: 'requests' },
  ]

  // AIGC START
  const usageCards = useMemo(
    () => [
      {
        key: 'input',
        title: '总输入 Token',
        value: usage.total_input_tokens || 0,
        valueStyle: { color: '#58f3ff' },
        className: 'metric-card metric-card--cyan',
      },
      {
        key: 'output',
        title: '总输出 Token',
        value: usage.total_output_tokens || 0,
        valueStyle: { color: '#45f7a1' },
        className: 'metric-card metric-card--green',
      },
      {
        key: 'cost',
        title: '总费用',
        value: usage.total_cost || 0,
        precision: 4,
        prefix: <DollarOutlined />,
        suffix: 'USD',
        valueStyle: { color: '#ff6b8a' },
        className: 'metric-card metric-card--magenta',
      },
    ],
    [usage.total_cost, usage.total_input_tokens, usage.total_output_tokens],
  )
  // AIGC END

  return (
    <div className="page-stack">
      {/* AIGC START */}
      <Card className="page-hero">
        <div className="page-hero__eyebrow">USAGE INTELLIGENCE</div>
        <div className="page-hero__content">
          <div>
            <Title level={3} style={{ color: '#fff', marginBottom: 8 }}>📈 用量统计</Title>
            <div className="page-hero__description">
              聚合全局 Token 消耗、成本趋势与模型分布，帮助你观察流量增长与资源消耗结构。
            </div>
          </div>
          <Space wrap size={[12, 12]}>
            <Tag color="cyan">天级记录 {daily.length}</Tag>
            <Tag color="purple">模型维度 {byModel.length}</Tag>
            <Tag color="green">输出 {Number(usage.total_output_tokens || 0).toLocaleString()}</Tag>
          </Space>
        </div>
      </Card>

      <Row gutter={[16, 16]}>
        {usageCards.map((item) => (
          <Col key={item.key} xs={24} sm={8}>
            <Card className={item.className}>
              <Statistic
                title={<span>{item.title}</span>}
                value={item.value}
                precision={item.precision}
                prefix={item.prefix}
                suffix={item.suffix}
                valueStyle={item.valueStyle}
              />
            </Card>
          </Col>
        ))}
      </Row>
      {/* AIGC END */}

      <Card title={<span style={{ color: '#fff' }}>每日用量</span>} className="table-panel">
        <Table columns={dailyColumns} dataSource={daily} rowKey="date" pagination={{ pageSize: 10 }} size="small" />
      </Card>

      <Card title={<span style={{ color: '#fff' }}>按模型统计</span>} className="table-panel">
        <Table columns={modelColumns} dataSource={byModel} rowKey="model" pagination={false} size="small" />
      </Card>
    </div>
  )
}
