import { useEffect, useMemo, useState } from 'react'
import { Alert, Button, Card, DatePicker, Form, Input, InputNumber, Modal, Popconfirm, Select, Space, Table, Tabs, Tag, Typography, message } from 'antd'
import { CopyOutlined, DeleteOutlined, EditOutlined, PlusOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { useNavigate } from 'react-router-dom'
import { createKey, deleteKey, getKeys, getModels, getSystemSettings, updateKey } from '../api'

const { Title, Text } = Typography
const CURRENT_UPSTREAM_USER_KEY = 'preferred_upstream_user_id'

export default function ApiKeys() {
  const navigate = useNavigate()
  const [keys, setKeys] = useState<any[]>([])
  const [models, setModels] = useState<any[]>([])
  const [systemSettings, setSystemSettings] = useState<any | null>(null)
  const [editingRecord, setEditingRecord] = useState<any | null>(null)
  const [currentUserId, setCurrentUserId] = useState<string>(() => localStorage.getItem(CURRENT_UPSTREAM_USER_KEY) || 'default')
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [newKey, setNewKey] = useState<string | null>(null)
  const [form] = Form.useForm()

  useEffect(() => {
    loadPageData()
  }, [])

  const loadPageData = async () => {
    await Promise.all([loadKeys(), loadModels(), loadSettings()])
  }

  const loadKeys = async () => {
    setLoading(true)
    try {
      const res = await getKeys()
      setKeys(res.data)
    } catch (e) {
      message.error('加载失败')
    }
    setLoading(false)
  }

  const loadModels = async () => {
    try {
      const res = await getModels()
      setModels(res.data)
    } catch (e) {
      message.error('加载模型列表失败')
    }
  }

  const loadSettings = async () => {
    try {
      const res = await getSystemSettings()
      setSystemSettings(res.data)
    } catch (e) {
      message.error('加载系统设置失败')
    }
  }

  const handleCreate = async () => {
    try {
      const values = await form.validateFields()
      const payload = {
        ...values,
        expires_at: values.expires_at ? values.expires_at.toISOString() : null,
      }
      localStorage.setItem(CURRENT_UPSTREAM_USER_KEY, payload.user_id)
      setCurrentUserId(payload.user_id)
      if (editingRecord) {
        await updateKey(editingRecord.id, payload)
        message.success('API Key 已更新')
      } else {
        const res = await createKey(payload)
        setNewKey(res.data.key)
        message.success('API Key 已创建')
      }
      setModalOpen(false)
      form.resetFields()
      setEditingRecord(null)
      loadKeys()
    } catch (e) {
      if ((e as { errorFields?: unknown[] })?.errorFields) {
        return
      }
      message.error(editingRecord ? '更新失败' : '创建失败')
    }
  }

  const handleDelete = async (id: string) => {
    try {
      await deleteKey(id)
      message.success('已吊销')
      loadKeys()
    } catch (e) {
      message.error('操作失败')
    }
  }

  const copyKey = (key: string) => {
    navigator.clipboard.writeText(key)
    message.success('已复制到剪贴板')
  }

  const openCreateModal = () => {
    setEditingRecord(null)
    form.resetFields()
    form.setFieldsValue({
      user_id: currentUserId || 'default',
      permissions: [],
      rate_limit: systemSettings?.default_rate_limit || 100,
      quota: systemSettings?.default_quota || 1000000,
    })
    setModalOpen(true)
  }

  const openEditModal = (record: any) => {
    setEditingRecord(record)
    form.setFieldsValue({
      ...record,
      expires_at: record.expires_at ? dayjs(record.expires_at) : null,
    })
    setModalOpen(true)
  }

  const gatewayOrigin = useMemo(() => window.location.origin, [])
  const openAIBaseUrl = `${gatewayOrigin}/v1`
  const anthropicBaseUrl = `${gatewayOrigin}/anthropic`
  const primaryKeyRecord = useMemo(
    () => keys.find((item) => item.enabled && item.user_id === currentUserId) || keys.find((item) => item.enabled) || null,
    [keys, currentUserId],
  )
  const activeKeyCount = useMemo(() => keys.filter((item) => item.enabled).length, [keys])
  const userCount = useMemo(() => new Set(keys.map((item) => item.user_id)).size, [keys])
  const exampleApiKey = newKey || 'sk-your-internal-api-key'

  // AIGC START
  const openAIPythonExample = `from openai import OpenAI

client = OpenAI(
    api_key="${exampleApiKey}",
    base_url="${openAIBaseUrl}",
)

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "你好"}],
)

print(response.choices[0].message.content)
`

  const openAIJavaScriptExample = `import OpenAI from "openai";

const client = new OpenAI({
  apiKey: "${exampleApiKey}",
  baseURL: "${openAIBaseUrl}",
});

const response = await client.chat.completions.create({
  model: "gpt-4o",
  messages: [{ role: "user", content: "你好" }],
});

console.log(response.choices[0].message.content);
`

  const anthropicPythonExample = `from anthropic import Anthropic

client = Anthropic(
    api_key="${exampleApiKey}",
    base_url="${anthropicBaseUrl}",
)

message = client.messages.create(
    model="claude-3-5-sonnet",
    max_tokens=1024,
    messages=[{"role": "user", "content": "你好"}],
)

print(message.content[0].text)
`

  const anthropicJavaScriptExample = `import Anthropic from "@anthropic-ai/sdk";

const client = new Anthropic({
  apiKey: "${exampleApiKey}",
  baseURL: "${anthropicBaseUrl}",
});

const message = await client.messages.create({
  model: "claude-3-5-sonnet",
  max_tokens: 1024,
  messages: [{ role: "user", content: "你好" }],
});

console.log(message.content[0].text);
`

  const openAICurlExample = `curl "${openAIBaseUrl}/chat/completions" \\
  -H "Content-Type: application/json" \\
  -H "Authorization: Bearer ${exampleApiKey}" \\
  -d '{
    "model": "gpt-4o",
    "messages": [
      { "role": "user", "content": "你好" }
    ]
  }'
`

  const anthropicCurlExample = `curl "${anthropicBaseUrl}/v1/messages" \\
  -H "Content-Type: application/json" \\
  -H "x-api-key: ${exampleApiKey}" \\
  -H "anthropic-version: 2023-06-01" \\
  -d '{
    "model": "claude-3-5-sonnet",
    "max_tokens": 1024,
    "messages": [
      { "role": "user", "content": "你好" }
    ]
  }'
`

  const openAIStreamCurlExample = `curl "${openAIBaseUrl}/chat/completions" \\
  -H "Content-Type: application/json" \\
  -H "Authorization: Bearer ${exampleApiKey}" \\
  -d '{
    "model": "gpt-4o",
    "stream": true,
    "messages": [
      { "role": "user", "content": "请用一句话介绍你自己" }
    ]
  }'
`

  const anthropicStreamCurlExample = `curl "${anthropicBaseUrl}/v1/messages" \\
  -H "Content-Type: application/json" \\
  -H "x-api-key: ${exampleApiKey}" \\
  -H "anthropic-version: 2023-06-01" \\
  -d '{
    "model": "claude-3-5-sonnet",
    "max_tokens": 1024,
    "stream": true,
    "messages": [
      { "role": "user", "content": "请用一句话介绍你自己" }
    ]
  }'
`
  // AIGC END

  const copyText = async (value: string, successText: string) => {
    await navigator.clipboard.writeText(value)
    message.success(successText)
  }

  const columns = [
    { title: '名称', dataIndex: 'name', key: 'name' },
    { title: 'Key 前缀', dataIndex: 'key_prefix', key: 'key_prefix', render: (t: string) => <code>{t}</code> },
    { title: '用户', dataIndex: 'user_id', key: 'user_id' },
    {
      title: '权限',
      dataIndex: 'permissions',
      key: 'permissions',
      render: (permissions: string[]) =>
        permissions?.length ? permissions.map((item) => <Tag key={item}>{item}</Tag>) : <Tag color="blue">全部模型</Tag>,
    },
    { title: '限流', dataIndex: 'rate_limit', key: 'rate_limit', render: (v: number) => `${v}/min` },
    { title: '配额', dataIndex: 'quota', key: 'quota', render: (v: number) => v.toLocaleString() },
    { title: '已用', dataIndex: 'quota_used', key: 'quota_used', render: (v: number) => v.toLocaleString() },
    {
      title: '状态', dataIndex: 'enabled', key: 'enabled',
      render: (v: boolean) => <Tag color={v ? 'green' : 'red'}>{v ? '活跃' : '已吊销'}</Tag>,
    },
    {
      title: '操作', key: 'action',
      render: (_: any, record: any) => (
        <Space>
          {/* AIGC START */}
          <Button type="link" icon={<EditOutlined />} onClick={() => openEditModal(record)}>
            编辑
          </Button>
          {/* AIGC END */}
          <Popconfirm title="确认吊销？" onConfirm={() => handleDelete(record.id)}>
            <Button type="link" danger icon={<DeleteOutlined />}>吊销</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div className="page-stack">
      <div className="page-heading" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16, gap: 12, flexWrap: 'wrap' }}>
        <Title level={3} style={{ color: '#fff', margin: 0 }}>🔑 API Key 管理</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={openCreateModal}>
          创建 Key
        </Button>
      </div>

      {/* AIGC START */}
      <Space direction="vertical" size="large" style={{ display: 'flex', marginBottom: 16 }}>
        <Card className="page-hero">
          <div className="page-hero__eyebrow">ACCESS CONTROL MATRIX</div>
          <div className="page-hero__content">
            <div>
              <Title level={3} style={{ color: '#fff', marginBottom: 8 }}>统一接入 / 单 Key 调度</Title>
              <div className="page-hero__description">
                通过一个内部 Key 对接多个上游账号，实现协议统一、额度隔离与自动切换。
              </div>
            </div>
            <Space wrap size={[12, 12]}>
              <Tag color="cyan">总 Key {keys.length}</Tag>
              <Tag color="green">活跃 {activeKeyCount}</Tag>
              <Tag color="purple">用户 {userCount}</Tag>
              <Tag color="blue">当前 {currentUserId || 'default'}</Tag>
            </Space>
          </div>
        </Card>

        <Card className="control-panel control-panel--primary">
          <div style={{ display: 'flex', justifyContent: 'space-between', gap: 16, flexWrap: 'wrap' }}>
            <div>
              <Title level={4} style={{ color: '#fff', marginTop: 0, marginBottom: 8 }}>
                API
              </Title>
              <Text type="secondary">
                用户只需绑定一个内部 API Key，即可使用已配置的模型；同一 `user_id` 下的 OpenAI compatible 与
                Anthropic 上游账号会自动参与调度，并在余额不足时自动切换。
              </Text>
              <div style={{ marginTop: 12 }}>
                <Text type="secondary">当前用户：</Text>
                <code>{currentUserId || 'default'}</code>
              </div>
            </div>
            <Space>
              <Button onClick={() => navigate('/upstream-accounts')}>管理上游账号池</Button>
              <Button type="primary" icon={<PlusOutlined />} onClick={openCreateModal}>
                API KEY
              </Button>
            </Space>
          </div>

          {primaryKeyRecord ? (
            <div style={{ marginTop: 16 }}>
              <Text strong style={{ color: '#fff' }}>推荐绑定 Key：</Text>
              <div style={{ marginTop: 8, display: 'flex', gap: 8, flexWrap: 'wrap', alignItems: 'center' }}>
                <code style={{ background: '#0f172a', padding: '6px 10px', borderRadius: 6 }}>{primaryKeyRecord.key_prefix}</code>
                <Tag color="blue">{primaryKeyRecord.user_id}</Tag>
                <Button size="small" icon={<EditOutlined />} onClick={() => openEditModal(primaryKeyRecord)}>
                  编辑当前 Key
                </Button>
              </div>
            </div>
          ) : (
            <Alert
              style={{ marginTop: 16 }}
              type="warning"
              showIcon
              message="当前还没有可用的内部 API Key"
              description="创建一个 API Key 后，客户端只需要绑定这个 Key 即可使用系统内已配置的模型。"
            />
          )}
        </Card>

        <Card title={<span style={{ color: '#fff' }}>BaseURL</span>} className="control-panel">
          <Space direction="vertical" size="middle" style={{ display: 'flex' }}>
            <div>
              <Text style={{ color: '#fff', display: 'block', marginBottom: 8 }}>OpenAI compatible baseURL</Text>
              <Space.Compact style={{ width: '100%' }}>
                <Input value={openAIBaseUrl} readOnly />
                <Button icon={<CopyOutlined />} onClick={() => copyText(openAIBaseUrl, '已复制 OpenAI compatible baseURL')} />
              </Space.Compact>
            </div>
            <div>
              <Text style={{ color: '#fff', display: 'block', marginBottom: 8 }}>Anthropic baseURL</Text>
              <Space.Compact style={{ width: '100%' }}>
                <Input value={anthropicBaseUrl} readOnly />
                <Button icon={<CopyOutlined />} onClick={() => copyText(anthropicBaseUrl, '已复制 Anthropic baseURL')} />
              </Space.Compact>
            </div>
          </Space>
        </Card>

        <Card title={<span style={{ color: '#fff' }}>接入代码示例</span>} className="control-panel">
          {/* AIGC START */}
          <Space direction="vertical" size="middle" style={{ display: 'flex' }}>
            <Alert
              type="info"
              showIcon
              message="流式接口说明"
              description="流式请求会返回 SSE 分片；使用 curl 调试时建议加上 -N（例如 curl -N ...），这样可以关闭输出缓冲，实时看到增量内容。"
            />
            <Tabs
              items={[
                {
                  key: 'openai',
                  label: 'OpenAI compatible',
                  children: (
                    <Space direction="vertical" size="middle" style={{ display: 'flex' }}>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <Text style={{ color: '#fff' }}>Python</Text>
                          <Button size="small" icon={<CopyOutlined />} onClick={() => copyText(openAIPythonExample, '已复制 OpenAI Python 示例')} />
                        </div>
                        <pre className="code-panel" style={{ margin: 0, padding: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{openAIPythonExample}</pre>
                      </div>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <Text style={{ color: '#fff' }}>JavaScript / TypeScript</Text>
                          <Button size="small" icon={<CopyOutlined />} onClick={() => copyText(openAIJavaScriptExample, '已复制 OpenAI JavaScript 示例')} />
                        </div>
                        <pre className="code-panel" style={{ margin: 0, padding: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{openAIJavaScriptExample}</pre>
                      </div>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <Text style={{ color: '#fff' }}>curl</Text>
                          <Button size="small" icon={<CopyOutlined />} onClick={() => copyText(openAICurlExample, '已复制 OpenAI curl 示例')} />
                        </div>
                        <pre className="code-panel" style={{ margin: 0, padding: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{openAICurlExample}</pre>
                      </div>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <Text style={{ color: '#fff' }}>curl（流式）</Text>
                          <Button size="small" icon={<CopyOutlined />} onClick={() => copyText(openAIStreamCurlExample, '已复制 OpenAI 流式 curl 示例')} />
                        </div>
                        <pre className="code-panel" style={{ margin: 0, padding: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{openAIStreamCurlExample}</pre>
                      </div>
                    </Space>
                  ),
                },
                {
                  key: 'anthropic',
                  label: 'Anthropic',
                  children: (
                    <Space direction="vertical" size="middle" style={{ display: 'flex' }}>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <Text style={{ color: '#fff' }}>Python</Text>
                          <Button size="small" icon={<CopyOutlined />} onClick={() => copyText(anthropicPythonExample, '已复制 Anthropic Python 示例')} />
                        </div>
                        <pre className="code-panel" style={{ margin: 0, padding: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{anthropicPythonExample}</pre>
                      </div>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <Text style={{ color: '#fff' }}>JavaScript / TypeScript</Text>
                          <Button size="small" icon={<CopyOutlined />} onClick={() => copyText(anthropicJavaScriptExample, '已复制 Anthropic JavaScript 示例')} />
                        </div>
                        <pre className="code-panel" style={{ margin: 0, padding: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{anthropicJavaScriptExample}</pre>
                      </div>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <Text style={{ color: '#fff' }}>curl</Text>
                          <Button size="small" icon={<CopyOutlined />} onClick={() => copyText(anthropicCurlExample, '已复制 Anthropic curl 示例')} />
                        </div>
                        <pre className="code-panel" style={{ margin: 0, padding: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{anthropicCurlExample}</pre>
                      </div>
                      <div>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <Text style={{ color: '#fff' }}>curl（流式）</Text>
                          <Button size="small" icon={<CopyOutlined />} onClick={() => copyText(anthropicStreamCurlExample, '已复制 Anthropic 流式 curl 示例')} />
                        </div>
                        <pre className="code-panel" style={{ margin: 0, padding: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-word' }}>{anthropicStreamCurlExample}</pre>
                      </div>
                    </Space>
                  ),
                },
              ]}
            />
          </Space>
          {/* AIGC END */}
        </Card>
      </Space>
      {/* AIGC END */}

      {newKey && (
        <Alert
          type="success"
          showIcon
          closable
          onClose={() => setNewKey(null)}
          message="API Key 已创建"
          description={
            <div>
              <Text strong>请妥善保存，此 Key 仅显示一次：</Text>
              <br />
              <code style={{ background: '#1a3a5c', padding: '4px 8px', borderRadius: 4, display: 'inline-block', marginTop: 8 }}>
                {newKey}
              </code>
              <Button type="link" icon={<CopyOutlined />} onClick={() => copyKey(newKey)}>复制</Button>
            </div>
          }
          style={{ marginBottom: 16 }}
        />
      )}

      <Card title={<span style={{ color: '#fff' }}>内部 Key 列表</span>} className="table-panel">
        <Table columns={columns} dataSource={keys} rowKey="id" loading={loading} />
      </Card>

      <Modal
        title={editingRecord ? '编辑 API Key' : '创建 API Key'}
        open={modalOpen}
        onOk={handleCreate}
        onCancel={() => {
          setModalOpen(false)
          setEditingRecord(null)
        }}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="名称" rules={[{ required: true }]}>
            <Input placeholder="如: 生产环境 Key" />
          </Form.Item>
          <Form.Item name="user_id" label="用户 ID" initialValue="default">
            <Input />
          </Form.Item>
          {/* AIGC START */}
          <Form.Item name="permissions" label="允许访问的模型">
            <Select
              mode="multiple"
              allowClear
              placeholder="为空表示允许全部模型"
              options={models.map((model) => ({
                value: model.name,
                label: `${model.display_name} (${model.name})`,
              }))}
            />
          </Form.Item>
          {/* AIGC END */}
          <Form.Item name="rate_limit" label="限流 (次/分钟)" initialValue={100}>
            <InputNumber min={1} max={10000} />
          </Form.Item>
          <Form.Item name="quota" label="月度配额 (tokens)" initialValue={1000000}>
            <InputNumber min={1} max={1000000000} />
          </Form.Item>
          {/* AIGC START */}
          <Form.Item name="expires_at" label="过期时间">
            <DatePicker showTime style={{ width: '100%' }} />
          </Form.Item>
          {/* AIGC END */}
        </Form>
      </Modal>
    </div>
  )
}
