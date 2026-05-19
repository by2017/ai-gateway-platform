import { useEffect, useMemo, useState } from 'react'
import {
  Card,
  Button,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Select,
  Space,
  Switch,
  Table,
  Tag,
  Typography,
  message,
} from 'antd'
import { DeleteOutlined, EditOutlined, PlusOutlined, ReloadOutlined, RedoOutlined, SearchOutlined, UserOutlined } from '@ant-design/icons'
import {
  createUpstreamAccount,
  deleteUpstreamAccount,
  getModels,
  getUpstreamAccounts,
  resetExhaustedUpstreamAccounts,
  resetUpstreamAccountBalance,
  updateUpstreamAccount,
} from '../api'

const { Title, Text } = Typography
const CURRENT_UPSTREAM_USER_KEY = 'preferred_upstream_user_id'

type UpstreamAccountRecord = {
  id: string
  name: string
  user_id: string
  provider: string
  api_type: string
  base_url: string
  api_key_prefix: string
  supported_models: string[]
  priority: number
  enabled: boolean
  balance_status: string
  last_balance_error?: string | null
  last_used_at?: string | null
}

type FormValues = {
  name: string
  user_id: string
  provider: string
  api_type: string
  base_url: string
  api_key?: string
  supported_models: string[]
  priority: number
  enabled: boolean
}

const providerOptions = [
  { value: 'OpenAI', label: 'OpenAI', apiType: 'openai', defaultBaseUrl: 'https://api.openai.com/v1' },
  { value: 'Anthropic', label: 'Anthropic', apiType: 'anthropic', defaultBaseUrl: 'https://api.anthropic.com/v1' },
]

const balanceColorMap: Record<string, string> = {
  available: 'green',
  exhausted: 'red',
  unknown: 'default',
}

export default function UpstreamAccounts() {
  const [accounts, setAccounts] = useState<UpstreamAccountRecord[]>([])
  const [models, setModels] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [editingRecord, setEditingRecord] = useState<UpstreamAccountRecord | null>(null)
  const [currentUserId, setCurrentUserId] = useState<string>(() => localStorage.getItem(CURRENT_UPSTREAM_USER_KEY) || '')
  const [filters, setFilters] = useState({
    user_id: '',
    api_type: undefined as string | undefined,
    balance_status: undefined as string | undefined,
  })
  const [form] = Form.useForm<FormValues>()
  const enabledCount = useMemo(() => accounts.filter((item) => item.enabled).length, [accounts])
  const exhaustedCount = useMemo(() => accounts.filter((item) => item.balance_status === 'exhausted').length, [accounts])
  const providerCount = useMemo(() => new Set(accounts.map((item) => item.provider)).size, [accounts])

  useEffect(() => {
    loadPageData()
  }, [])

  const loadPageData = async () => {
    setLoading(true)
    try {
      const accountQuery = {
        user_id: filters.user_id || undefined,
        api_type: filters.api_type,
        balance_status: filters.balance_status,
      }
      const [accountRes, modelRes] = await Promise.all([getUpstreamAccounts(accountQuery), getModels()])
      setAccounts(accountRes.data)
      setModels(modelRes.data)
    } catch (error) {
      message.error('加载上游账号池失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadPageData()
  }, [filters.user_id, filters.api_type, filters.balance_status])

  const openCreateModal = () => {
    setEditingRecord(null)
    form.resetFields()
    form.setFieldsValue({
      user_id: currentUserId || 'default',
      provider: 'OpenAI',
      api_type: 'openai',
      base_url: 'https://api.openai.com/v1',
      supported_models: [],
      priority: 0,
      enabled: true,
    })
    setModalOpen(true)
  }

  const openEditModal = (record: UpstreamAccountRecord) => {
    setEditingRecord(record)
    form.setFieldsValue({
      name: record.name,
      user_id: record.user_id,
      provider: record.provider,
      api_type: record.api_type,
      base_url: record.base_url,
      supported_models: record.supported_models || [],
      priority: record.priority,
      enabled: record.enabled,
      api_key: '',
    })
    setModalOpen(true)
  }

  const handleProviderChange = (provider: string) => {
    const matchedProvider = providerOptions.find((item) => item.value === provider)
    if (!matchedProvider) return
    form.setFieldsValue({
      provider: matchedProvider.value,
      api_type: matchedProvider.apiType,
      base_url: matchedProvider.defaultBaseUrl,
    })
  }

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields()
      const payload = {
        ...values,
        supported_models: values.supported_models || [],
      }

      if (editingRecord) {
        await updateUpstreamAccount(editingRecord.id, {
          ...payload,
          api_key: payload.api_key || undefined,
        })
        message.success('上游账号已更新')
      } else {
        await createUpstreamAccount({
          ...payload,
          api_key: payload.api_key || '',
        })
        message.success('上游账号已创建')
      }

      if (payload.user_id) {
        localStorage.setItem(CURRENT_UPSTREAM_USER_KEY, payload.user_id)
        setCurrentUserId(payload.user_id)
      }

      setModalOpen(false)
      setEditingRecord(null)
      form.resetFields()
      loadPageData()
    } catch (error: any) {
      if (error?.errorFields) return
      message.error(editingRecord ? '更新失败' : '创建失败')
    }
  }

  const handleDelete = async (id: string) => {
    try {
      await deleteUpstreamAccount(id)
      message.success('上游账号已删除')
      loadPageData()
    } catch (error) {
      message.error('删除失败')
    }
  }

  const handleResetBalance = async (id: string) => {
    try {
      await resetUpstreamAccountBalance(id)
      message.success('余额状态已重置')
      loadPageData()
    } catch (error) {
      message.error('重置失败')
    }
  }

  const resetFilters = () => {
    setFilters({
      user_id: '',
      api_type: undefined,
      balance_status: undefined,
    })
  }

  const applyCurrentUserFilter = () => {
    if (!currentUserId) {
      message.info('当前还没有记录的用户 ID，请先创建或编辑一条上游账号')
      return
    }
    setFilters((prev) => ({ ...prev, user_id: currentUserId }))
  }

  const handleBatchResetExhausted = async () => {
    try {
      const params = {
        user_id: filters.user_id || undefined,
        api_type: filters.api_type,
      }
      const res = await resetExhaustedUpstreamAccounts(params)
      message.success(`已重置 ${res.data.updated_count} 个 exhausted 账号`)
      loadPageData()
    } catch (error) {
      message.error('批量重置失败')
    }
  }

  const columns = [
    { title: '名称', dataIndex: 'name', key: 'name' },
    { title: '用户 ID', dataIndex: 'user_id', key: 'user_id' },
    { title: '厂商', dataIndex: 'provider', key: 'provider', render: (value: string) => <Tag color="blue">{value}</Tag> },
    { title: '协议', dataIndex: 'api_type', key: 'api_type', render: (value: string) => <Tag>{value}</Tag> },
    { title: 'Base URL', dataIndex: 'base_url', key: 'base_url', render: (value: string) => <code>{value}</code> },
    { title: 'Key 前缀', dataIndex: 'api_key_prefix', key: 'api_key_prefix', render: (value: string) => <code>{value}</code> },
    {
      title: '支持模型',
      dataIndex: 'supported_models',
      key: 'supported_models',
      render: (modelsValue: string[]) =>
        modelsValue?.length ? modelsValue.map((item) => <Tag key={item}>{item}</Tag>) : <Tag color="geekblue">全部模型</Tag>,
    },
    { title: '优先级', dataIndex: 'priority', key: 'priority' },
    {
      title: '余额状态',
      dataIndex: 'balance_status',
      key: 'balance_status',
      render: (value: string) => <Tag color={balanceColorMap[value] || 'default'}>{value}</Tag>,
    },
    {
      title: '状态',
      dataIndex: 'enabled',
      key: 'enabled',
      render: (value: boolean) => <Tag color={value ? 'green' : 'red'}>{value ? '启用' : '禁用'}</Tag>,
    },
    {
      title: '最近错误',
      dataIndex: 'last_balance_error',
      key: 'last_balance_error',
      render: (value: string | null | undefined) => (value ? <Text type="danger">{value.slice(0, 60)}</Text> : '-'),
    },
    {
      title: '操作',
      key: 'action',
      render: (_: unknown, record: UpstreamAccountRecord) => (
        <Space>
          {/* AIGC START */}
          {record.balance_status === 'exhausted' && (
            <Button type="link" icon={<RedoOutlined />} onClick={() => handleResetBalance(record.id)}>
              重置余额状态
            </Button>
          )}
          {/* AIGC END */}
          <Button type="link" icon={<EditOutlined />} onClick={() => openEditModal(record)}>
            编辑
          </Button>
          <Popconfirm title="确认删除这个上游账号？" onConfirm={() => handleDelete(record.id)}>
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div className="page-stack">
      <Card className="page-hero">
        {/* AIGC START */}
        <div className="page-hero__eyebrow">UPSTREAM FAILOVER MATRIX</div>
        <div className="page-hero__content">
          <div>
            <Title level={3} style={{ color: '#fff', marginBottom: 8 }}>
              上游账号池
            </Title>
            <div className="page-hero__description">
              为同一个用户绑定多个 OpenAI / Anthropic 账号，在余额不足、额度耗尽或供应波动时自动切换。
            </div>
            {currentUserId ? (
              <div style={{ marginTop: 10 }}>
                <Text type="secondary">当前用户：<code>{currentUserId}</code></Text>
              </div>
            ) : null}
          </div>
          <Space wrap size={[12, 12]}>
            <Tag color="blue">账号 {accounts.length}</Tag>
            <Tag color="green">启用 {enabledCount}</Tag>
            <Tag color="red">Exhausted {exhaustedCount}</Tag>
            <Tag color="purple">厂商 {providerCount}</Tag>
          </Space>
        </div>
        {/* AIGC END */}
      </Card>

      <div className="page-heading" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16, gap: 12, flexWrap: 'wrap' }}>
        <div>
          <Text type="secondary">管理自动切换账号、筛选余额状态并执行批量恢复操作</Text>
        </div>
        <Space>
          <Button icon={<ReloadOutlined />} onClick={loadPageData}>
            刷新
          </Button>
          {/* AIGC START */}
          <Button icon={<UserOutlined />} onClick={applyCurrentUserFilter}>
            只看当前用户
          </Button>
          <Popconfirm
            title="确认批量重置 exhausted 账号？"
            description="会根据当前筛选条件重置 exhausted 状态为 unknown。"
            onConfirm={handleBatchResetExhausted}
          >
            <Button icon={<RedoOutlined />} disabled={!accounts.some((item) => item.balance_status === 'exhausted')}>
              批量重置 exhausted
            </Button>
          </Popconfirm>
          {/* AIGC END */}
          <Button type="primary" icon={<PlusOutlined />} onClick={openCreateModal}>
            添加上游账号
          </Button>
        </Space>
      </div>

      {/* AIGC START */}
      <Card className="control-panel" style={{ marginBottom: 16 }}>
        <Space wrap size="middle">
          <Input
            allowClear
            prefix={<SearchOutlined />}
            placeholder="按用户 ID 筛选"
            value={filters.user_id}
            onChange={(event) => {
              const nextUserId = event.target.value.trim()
              setFilters((prev) => ({ ...prev, user_id: nextUserId }))
              if (nextUserId) {
                localStorage.setItem(CURRENT_UPSTREAM_USER_KEY, nextUserId)
                setCurrentUserId(nextUserId)
              }
            }}
            style={{ width: 220 }}
          />
          <Select
            allowClear
            placeholder="按协议筛选"
            value={filters.api_type}
            onChange={(value) => setFilters((prev) => ({ ...prev, api_type: value }))}
            options={[
              { value: 'openai', label: 'openai' },
              { value: 'anthropic', label: 'anthropic' },
            ]}
            style={{ width: 180 }}
          />
          <Select
            allowClear
            placeholder="按余额状态筛选"
            value={filters.balance_status}
            onChange={(value) => setFilters((prev) => ({ ...prev, balance_status: value }))}
            options={[
              { value: 'unknown', label: 'unknown' },
              { value: 'available', label: 'available' },
              { value: 'exhausted', label: 'exhausted' },
            ]}
            style={{ width: 180 }}
          />
          <Button onClick={resetFilters}>清空筛选</Button>
        </Space>
      </Card>
      {/* AIGC END */}

      <Card title={<span style={{ color: '#fff' }}>账号矩阵</span>} className="table-panel">
        <Table columns={columns} dataSource={accounts} rowKey="id" loading={loading} scroll={{ x: 1500 }} />
      </Card>

      <Modal
        title={editingRecord ? '编辑上游账号' : '新增上游账号'}
        open={modalOpen}
        onOk={handleSubmit}
        onCancel={() => {
          setModalOpen(false)
          setEditingRecord(null)
        }}
        width={720}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="名称" rules={[{ required: true, message: '请输入名称' }]}>
            <Input placeholder="如：OpenAI 主账号" />
          </Form.Item>

          <Form.Item name="user_id" label="用户 ID" rules={[{ required: true, message: '请输入用户 ID' }]}>
            <Input placeholder="如：by2017" />
          </Form.Item>

          <Space wrap size="large" style={{ display: 'flex' }}>
            <Form.Item name="provider" label="厂商" rules={[{ required: true, message: '请选择厂商' }]}>
              <Select
                options={providerOptions.map((item) => ({ value: item.value, label: item.label }))}
                onChange={handleProviderChange}
                style={{ width: 220 }}
              />
            </Form.Item>

            <Form.Item name="api_type" label="协议类型" rules={[{ required: true, message: '请选择协议类型' }]}>
              <Select
                options={[
                  { value: 'openai', label: 'openai' },
                  { value: 'anthropic', label: 'anthropic' },
                ]}
                style={{ width: 220 }}
              />
            </Form.Item>
          </Space>

          <Form.Item name="base_url" label="Base URL" rules={[{ required: true, message: '请输入 Base URL' }]}>
            <Input placeholder="如：https://api.openai.com/v1" />
          </Form.Item>

          <Form.Item
            name="api_key"
            label={editingRecord ? '新的 API Key（留空则不修改）' : 'API Key'}
            rules={editingRecord ? [] : [{ required: true, message: '请输入 API Key' }]}
          >
            <Input.Password placeholder="输入上游厂商账号的 API Key" />
          </Form.Item>

          <Form.Item name="supported_models" label="支持模型">
            <Select
              mode="multiple"
              allowClear
              placeholder="为空表示该账号适配所有模型"
              options={models.map((model) => ({
                value: model.name,
                label: `${model.display_name} (${model.name})`,
              }))}
            />
          </Form.Item>

          <Space wrap size="large" style={{ display: 'flex' }}>
            <Form.Item name="priority" label="优先级">
              <InputNumber min={-999} max={999} style={{ width: 220 }} />
            </Form.Item>

            <Form.Item name="enabled" label="启用" valuePropName="checked">
              <Switch />
            </Form.Item>
          </Space>
        </Form>
      </Modal>
    </div>
  )
}
