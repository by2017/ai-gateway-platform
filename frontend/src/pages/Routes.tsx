import { useEffect, useMemo, useState } from 'react'
import { Table, Button, Tag, Space, Modal, Form, Input, Select, InputNumber, Switch, Typography, message, Popconfirm, Card } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { getRoutes, createRoute, updateRoute, deleteRoute } from '../api'

const { Title, Text } = Typography

export default function Routes() {
  const [routes, setRoutes] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [form] = Form.useForm()

  useEffect(() => { loadRoutes() }, [])

  const loadRoutes = async () => {
    setLoading(true)
    try {
      const res = await getRoutes()
      setRoutes(res.data)
    } catch (e) {
      message.error('加载失败')
    }
    setLoading(false)
  }

  const handleCreate = () => {
    setEditingId(null)
    form.resetFields()
    form.setFieldsValue({ strategy: 'fallback', enabled: true, priority: 0 })
    setModalOpen(true)
  }

  const handleEdit = (record: any) => {
    setEditingId(record.id)
    form.setFieldsValue({
      ...record,
      targets: JSON.stringify(record.targets),
      fallback_targets: JSON.stringify(record.fallback_targets),
    })
    setModalOpen(true)
  }

  const handleDelete = async (id: string) => {
    try {
      await deleteRoute(id)
      message.success('删除成功')
      loadRoutes()
    } catch (e) {
      message.error('删除失败')
    }
  }

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields()
      // 解析 JSON 字段
      if (typeof values.targets === 'string') {
        values.targets = JSON.parse(values.targets || '[]')
      }
      if (typeof values.fallback_targets === 'string') {
        values.fallback_targets = JSON.parse(values.fallback_targets || '[]')
      }
      if (editingId) {
        await updateRoute(editingId, values)
        message.success('更新成功')
      } else {
        await createRoute(values)
        message.success('创建成功')
      }
      setModalOpen(false)
      loadRoutes()
    } catch (e) {}
  }

  const columns = [
    { title: '名称', dataIndex: 'name', key: 'name' },
    { title: '匹配模型', dataIndex: 'match_model', key: 'match_model', render: (t: string) => <code>{t}</code> },
    { title: '策略', dataIndex: 'strategy', key: 'strategy', render: (t: string) => <Tag color="purple">{t}</Tag> },
    { title: '优先级', dataIndex: 'priority', key: 'priority' },
    {
      title: '状态', dataIndex: 'enabled', key: 'enabled',
      render: (v: boolean) => <Tag color={v ? 'green' : 'red'}>{v ? '启用' : '禁用'}</Tag>,
    },
    {
      title: '操作', key: 'action',
      render: (_: any, record: any) => (
        <Space>
          <Button type="link" icon={<EditOutlined />} onClick={() => handleEdit(record)}>编辑</Button>
          <Popconfirm title="确认删除？" onConfirm={() => handleDelete(record.id)}>
            <Button type="link" danger icon={<DeleteOutlined />}>删除</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  // AIGC START
  const enabledCount = useMemo(() => routes.filter((item) => item.enabled).length, [routes])
  const fallbackCount = useMemo(() => routes.filter((item) => item.strategy === 'fallback').length, [routes])
  // AIGC END

  return (
    <div className="page-stack">
      {/* AIGC START */}
      <Card className="page-hero">
        <div className="page-hero__eyebrow">ROUTING ORCHESTRATION</div>
        <div className="page-hero__content">
          <div>
            <Title level={3} style={{ color: '#fff', marginBottom: 8 }}>🔄 路由配置</Title>
            <div className="page-hero__description">
              配置模型匹配规则、优先级和降级目标，让请求在成本、延迟与可用性之间自动取得平衡。
            </div>
          </div>
          <Space wrap size={[12, 12]}>
            <Tag color="blue">规则 {routes.length}</Tag>
            <Tag color="green">启用 {enabledCount}</Tag>
            <Tag color="purple">Fallback {fallbackCount}</Tag>
          </Space>
        </div>
      </Card>
      {/* AIGC END */}

      <div className="page-heading" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16, gap: 12, flexWrap: 'wrap' }}>
        <Text type="secondary">维护模型匹配、目标池和备用策略</Text>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>添加规则</Button>
      </div>

      <Card title={<span style={{ color: '#fff' }}>路由规则矩阵</span>} className="table-panel">
        <Table columns={columns} dataSource={routes} rowKey="id" loading={loading} />
      </Card>

      <Modal title={editingId ? '编辑路由' : '添加路由'} open={modalOpen} onOk={handleSubmit} onCancel={() => setModalOpen(false)} width={640}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="规则名称" rules={[{ required: true }]}>
            <Input placeholder="如: gpt4o-fallback" />
          </Form.Item>
          <Form.Item name="match_model" label="匹配模型" rules={[{ required: true }]}>
            <Input placeholder="如: gpt-4o" />
          </Form.Item>
          <Form.Item name="strategy" label="路由策略">
            <Select options={[
              { value: 'fallback', label: 'Fallback 降级' },
              { value: 'round_robin', label: '轮询' },
              { value: 'lowest_cost', label: '最低成本' },
              { value: 'lowest_latency', label: '最低延迟' },
            ]} />
          </Form.Item>
          <Form.Item name="targets" label="目标模型 (JSON 数组)">
            <Input.TextArea rows={3} placeholder='[{"model":"gpt-4o","provider":"openai","weight":80}]' />
          </Form.Item>
          <Form.Item name="fallback_targets" label="备用模型 (JSON 数组)">
            <Input.TextArea rows={3} placeholder='[{"model":"deepseek-v3","provider":"deepseek","weight":100}]' />
          </Form.Item>
          <Form.Item name="priority" label="优先级">
            <InputNumber min={0} max={100} />
          </Form.Item>
          <Form.Item name="enabled" label="启用" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
