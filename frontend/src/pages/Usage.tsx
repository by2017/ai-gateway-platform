import { useEffect, useState } from 'react'
import { Card, Col, Row, Statistic, Table, Typography } from 'antd'
import { DollarOutlined, ThunderboltOutlined, ArrowUpOutlined } from '@ant-design/icons'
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

  return (
    <div>
      <Title level={3} style={{ color: '#fff', marginBottom: 24 }}>📈 用量统计</Title>

      <Row gutter={[16, 16]} style={{ marginBottom: 24 }}>
        <Col xs={24} sm={8}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>总输入 Token</span>}
              value={usage.total_input_tokens || 0}
              valueStyle={{ color: '#1677ff' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>总输出 Token</span>}
              value={usage.total_output_tokens || 0}
              valueStyle={{ color: '#52c41a' }}
            />
          </Card>
        </Col>
        <Col xs={24} sm={8}>
          <Card style={{ background: '#16213e', border: '1px solid #1a3a5c' }}>
            <Statistic
              title={<span style={{ color: '#8c8c8c' }}>总费用</span>}
              value={usage.total_cost || 0}
              precision={4}
              prefix={<DollarOutlined />}
              suffix="USD"
              valueStyle={{ color: '#ff4d4f' }}
            />
          </Card>
        </Col>
      </Row>

      <Card
        title={<span style={{ color: '#fff' }}>每日用量</span>}
        style={{ marginBottom: 24, background: '#16213e', border: '1px solid #1a3a5c' }}
      >
        <Table columns={dailyColumns} dataSource={daily} rowKey="date" pagination={{ pageSize: 10 }} size="small" />
      </Card>

      <Card
        title={<span style={{ color: '#fff' }}>按模型统计</span>}
        style={{ background: '#16213e', border: '1px solid #1a3a5c' }}
      >
        <Table columns={modelColumns} dataSource={byModel} rowKey="model" pagination={false} size="small" />
      </Card>
    </div>
  )
}
