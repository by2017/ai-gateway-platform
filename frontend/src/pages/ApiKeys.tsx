import { useEffect, useState } from 'react'
import { Alert, Button, DatePicker, Form, Input, InputNumber, Modal, Popconfirm, Select, Space, Table, Tag, Typography, message } from 'antd'
import { CopyOutlined, DeleteOutlined, EditOutlined, PlusOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import { createKey, deleteKey, getKeys, getModels, getSystemSettings, updateKey } from '../api'

const { Title, Text } = Typography

export default function ApiKeys() {
  const [keys, setKeys] = useState<any[]>([])
  // AIGC START
  const [models, setModels] = useState<any[]>([])
  const [systemSettings, setSystemSettings] = useState<any | null>(null)
  const [editingRecord, setEditingRecord] = useState<any | null>(null)
  // AIGC END
  const [loading, setLoading] = useState(false)
  const [modalOpen, setModalOpen] = useState(false)
  const [newKey, setNewKey] = useState<string | null>(null)
  const [form] = Form.useForm()

  useEffect(() => {
    loadPageData()
  }, [])

  // AIGC START
  const loadPageData = async () => {
    await Promise.all([loadKeys(), loadModels(), loadSettings()])
  }
  // AIGC END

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

  // AIGC START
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
  // AIGC END

  const handleCreate = async () => {
    try {
      const values = await form.validateFields()
      // AIGC START
      const payload = {
        ...values,
        expires_at: values.expires_at ? values.expires_at.toISOString() : null,
      }
      if (editingRecord) {
        await updateKey(editingRecord.id, payload)
        message.success('API Key 已更新')
      } else {
        const res = await createKey(payload)
        setNewKey(res.data.key)
        message.success('API Key 已创建')
      }
      // AIGC END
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

  // AIGC START
  const openCreateModal = () => {
    setEditingRecord(null)
    form.resetFields()
    form.setFieldsValue({
      user_id: 'default',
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
  // AIGC END

  const columns = [
    { title: '名称', dataIndex: 'name', key: 'name' },
    { title: 'Key 前缀', dataIndex: 'key_prefix', key: 'key_prefix', render: (t: string) => <code>{t}</code> },
    { title: '用户', dataIndex: 'user_id', key: 'user_id' },
    // AIGC START
    {
      title: '权限',
      dataIndex: 'permissions',
      key: 'permissions',
      render: (permissions: string[]) =>
        permissions?.length ? permissions.map((item) => <Tag key={item}>{item}</Tag>) : <Tag color="blue">全部模型</Tag>,
    },
    // AIGC END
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
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 16 }}>
        <Title level={3} style={{ color: '#fff', margin: 0 }}>🔑 API Key 管理</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={openCreateModal}>
          创建 Key
        </Button>
      </div>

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

      <Table columns={columns} dataSource={keys} rowKey="id" loading={loading} />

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
