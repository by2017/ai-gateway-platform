import { useEffect, useMemo, useState } from 'react'
import { Table, Button, Tag, Space, Modal, Form, Input, Select, InputNumber, Switch, Typography, message, Popconfirm, Card } from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import { getModels, createModel, updateModel, deleteModel } from '../api'

const { Title, Text } = Typography

export default function Models() {
  const [models, setModels] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [form] = Form.useForm()

  useEffect(() => { loadModels() }, [])

  const loadModels = async () => {
    setLoading(true)
    try {
      const res = await getModels()
      setModels(res.data)
    } catch (e) {
      message.error('加载模型列表失败')
    }
    setLoading(false)
  }

  const handleCreate = () => {
    setEditingId(null)
    form.resetFields()
    setModalOpen(true)
  }

  const handleEdit = (record: any) => {
    setEditingId(record.id)
    form.setFieldsValue(record)
    setModalOpen(true)
  }

  const handleDelete = async (id: string) => {
    try {
      await deleteModel(id)
      message.success('删除成功')
      loadModels()
    } catch (e) {
      message.error('删除失败')
    }
  }

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields()
      if (editingId) {
        await updateModel(editingId, values)
        message.success('更新成功')
      } else {
        await createModel(values)
        message.success('创建成功')
      }
      setModalOpen(false)
      loadModels()
    } catch (e) {
      // validation error
    }
  }

  const columns = [
    { title: '模型名称', dataIndex: 'name', key: 'name', render: (t: string) => <code>{t}</code> },
    { title: '显示名', dataIndex: 'display_name', key: 'display_name' },
    { title: '厂商', dataIndex: 'provider', key: 'provider', render: (t: string) => <Tag color="blue">{t}</Tag> },
    { title: 'API 类型', dataIndex: 'api_type', key: 'api_type', render: (t: string) => <Tag>{t}</Tag> },
    {
      title: '能力', dataIndex: 'capabilities', key: 'capabilities',
      render: (caps: string[]) => caps?.map((c: string) => <Tag key={c} color="green">{c}</Tag>) || [],
    },
    { title: '输入价格', dataIndex: 'price_input', key: 'price_input', render: (v: number) => `$${v}/1M` },
    { title: '输出价格', dataIndex: 'price_output', key: 'price_output', render: (v: number) => `$${v}/1M` },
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
  const enabledCount = useMemo(() => models.filter((item) => item.enabled).length, [models])
  const providerCount = useMemo(() => new Set(models.map((item) => item.provider)).size, [models])
  // AIGC END

  return (
    <div className="page-stack">
      {/* AIGC START */}
      <Card className="page-hero">
        <div className="page-hero__eyebrow">MODEL REGISTRY</div>
        <div className="page-hero__content">
          <div>
            <Title level={3} style={{ color: '#fff', marginBottom: 8 }}>🤖 模型管理</Title>
            <div className="page-hero__description">
              统一维护模型目录、协议类型、价格能力与启用状态，作为整个调度系统的基础资产层。
            </div>
          </div>
          <Space wrap size={[12, 12]}>
            <Tag color="blue">模型 {models.length}</Tag>
            <Tag color="green">启用 {enabledCount}</Tag>
            <Tag color="purple">厂商 {providerCount}</Tag>
          </Space>
        </div>
      </Card>
      {/* AIGC END */}

      <div className="page-heading" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16, gap: 12, flexWrap: 'wrap' }}>
        <Text type="secondary">维护模型元数据、定价和能力标签</Text>
        <Button type="primary" icon={<PlusOutlined />} onClick={handleCreate}>添加模型</Button>
      </div>

      <Card title={<span style={{ color: '#fff' }}>模型目录</span>} className="table-panel">
        <Table columns={columns} dataSource={models} rowKey="id" loading={loading} />
      </Card>

      <Modal
        title={editingId ? '编辑模型' : '添加模型'}
        open={modalOpen}
        onOk={handleSubmit}
        onCancel={() => setModalOpen(false)}
        width={640}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="模型名称" rules={[{ required: true }]}>
            <Input placeholder="如: gpt-4o" />
          </Form.Item>
          <Form.Item name="display_name" label="显示名" rules={[{ required: true }]}>
            <Input placeholder="如: GPT-4o" />
          </Form.Item>
          <Form.Item name="provider" label="厂商" rules={[{ required: true }]}>
            <Input placeholder="如: OpenAI" />
          </Form.Item>
          <Form.Item name="api_type" label="API 类型" rules={[{ required: true }]}>
            <Select options={[
              { value: 'openai', label: 'OpenAI 兼容' },
              { value: 'anthropic', label: 'Anthropic' },
              { value: 'google', label: 'Google Gemini' },
              { value: 'deepseek', label: 'DeepSeek' },
              { value: 'qwen', label: '通义千问' },
              { value: 'zhipu', label: '智谱 AI' },
              { value: 'moonshot', label: 'Moonshot' },
              { value: 'baichuan', label: '百川' },
              { value: 'minimax', label: 'MiniMax' },
              { value: 'baidu', label: '百度文心' },
              { value: 'xunfei', label: '讯飞星火' },
              { value: 'ollama', label: 'Ollama 本地' },
            ]} />
          </Form.Item>
          <Form.Item name="api_endpoint" label="API 端点" rules={[{ required: true }]}>
            <Input placeholder="如: https://api.openai.com" />
          </Form.Item>
          <Form.Item name="api_key" label="API Key">
            <Input.Password placeholder="厂商 API Key" />
          </Form.Item>
          <Form.Item name="capabilities" label="能力标签">
            <Select mode="multiple" options={[
              { value: 'chat', label: 'Chat' },
              // AIGC START
              { value: 'completion', label: 'Completion' },
              // AIGC END
              { value: 'vision', label: 'Vision' },
              { value: 'embedding', label: 'Embedding' },
              { value: 'image', label: 'Image' },
              { value: 'audio', label: 'Audio' },
            ]} />
          </Form.Item>
          <Space>
            <Form.Item name="price_input" label="输入价格 ($/1M tokens)">
              <InputNumber min={0} step={0.01} />
            </Form.Item>
            <Form.Item name="price_output" label="输出价格 ($/1M tokens)">
              <InputNumber min={0} step={0.01} />
            </Form.Item>
          </Space>
          <Form.Item name="enabled" label="启用" valuePropName="checked">
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
