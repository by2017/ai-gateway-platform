import { useEffect, useState } from 'react'
import { Table, Tag, Typography, Input, Space, Button } from 'antd'
import { SearchOutlined, ReloadOutlined } from '@ant-design/icons'
import { getAuditLogs } from '../api'

const { Title } = Typography

export default function AuditLogs() {
  const [logs, setLogs] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [modelFilter, setModelFilter] = useState('')

  useEffect(() => { loadLogs() }, [])

  const loadLogs = async () => {
    setLoading(true)
    try {
      const params: any = { limit: 200 }
      if (modelFilter) params.model = modelFilter
      const res = await getAuditLogs(params)
      setLogs(res.data)
    } catch (e) {
      console.error(e)
    }
    setLoading(false)
  }

  const columns = [
    { title: '请求 ID', dataIndex: 'request_id', key: 'request_id', render: (t: string) => <code style={{ fontSize: 12 }}>{t}</code> },
    { title: '模型', dataIndex: 'model', key: 'model', render: (t: string) => <Tag color="blue">{t}</Tag> },
    { title: '厂商', dataIndex: 'provider', key: 'provider' },
    {
      title: '状态', dataIndex: 'status_code', key: 'status_code',
      render: (v: number) => (
        <Tag color={v < 400 ? 'green' : v < 500 ? 'orange' : 'red'}>{v}</Tag>
      ),
    },
    { title: '输入 Token', dataIndex: 'input_tokens', key: 'input_tokens', render: (v: number) => v.toLocaleString() },
    { title: '输出 Token', dataIndex: 'output_tokens', key: 'output_tokens', render: (v: number) => v.toLocaleString() },
    { title: '延迟 (ms)', dataIndex: 'latency_ms', key: 'latency_ms', render: (v: number) => `${v.toFixed(0)}ms` },
    { title: '费用 ($)', dataIndex: 'cost', key: 'cost', render: (v: number) => `$${v.toFixed(4)}` },
    { title: '错误', dataIndex: 'error_message', key: 'error_message', render: (t: string) => t ? <Tag color="red">{t.slice(0, 50)}</Tag> : '-' },
    { title: '时间', dataIndex: 'created_at', key: 'created_at', render: (t: string) => t ? new Date(t).toLocaleString() : '-' },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={3} style={{ color: '#fff', margin: 0 }}>📋 审计日志</Title>
        <Space>
          <Input
            placeholder="按模型筛选"
            value={modelFilter}
            onChange={(e) => setModelFilter(e.target.value)}
            style={{ width: 200 }}
            prefix={<SearchOutlined />}
          />
          <Button icon={<ReloadOutlined />} onClick={loadLogs}>刷新</Button>
        </Space>
      </div>

      <Table
        columns={columns}
        dataSource={logs}
        rowKey="id"
        loading={loading}
        pagination={{ pageSize: 20, showSizeChanger: true }}
        size="small"
        scroll={{ x: 1200 }}
      />
    </div>
  )
}
