// AIGC START
import { useEffect, useState } from 'react'
import { Button, Card, Form, Input, InputNumber, Space, Switch, Tag, Typography, message } from 'antd'
import { getSystemSettings, updateSystemSettings } from '../api'

const { Title, Text } = Typography

type SettingsFormValues = {
  app_name: string
  default_rate_limit: number
  default_quota: number
  cost_alert_threshold: number
  audit_log_retention_days: number
  allowed_origins: string
  maintenance_mode: boolean
}

export default function Settings() {
  const [form] = Form.useForm<SettingsFormValues>()
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)

  const loadSettings = async () => {
    setLoading(true)
    try {
      const res = await getSystemSettings()
      form.setFieldsValue({
        ...res.data,
        allowed_origins: (res.data.allowed_origins || []).join('\n'),
      })
    } catch (error) {
      message.error('加载系统设置失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSettings()
  }, [])

  const handleSubmit = async () => {
    try {
      const values = await form.validateFields()
      setSaving(true)
      await updateSystemSettings({
        ...values,
        allowed_origins: values.allowed_origins
          .split('\n')
          .map((item) => item.trim())
          .filter(Boolean),
      })
      message.success('系统设置已保存')
      loadSettings()
    } catch (error) {
      if ((error as { errorFields?: unknown[] })?.errorFields) {
        return
      }
      message.error('保存系统设置失败')
    } finally {
      setSaving(false)
    }
  }

  return (
    <Space direction="vertical" size="large" style={{ display: 'flex' }}>
      <Card className="page-hero">
        <div className="page-hero__eyebrow">SYSTEM GOVERNANCE</div>
        <div className="page-hero__content">
          <div>
            <Title level={3} style={{ color: '#fff', marginBottom: 8 }}>
              系统设置
            </Title>
            <div className="page-hero__description">
              统一维护默认限流、配额、告警阈值、日志策略和跨域配置，保证整个平台行为一致。
            </div>
          </div>
          <Space wrap size={[12, 12]}>
            <Tag color="blue">系统配置</Tag>
            <Tag color="green">可保存</Tag>
            <Tag color="purple">跨域控制</Tag>
          </Space>
        </div>
      </Card>

      <Card loading={loading} className="control-panel">
        <Form form={form} layout="vertical">
          <Form.Item name="app_name" label="系统名称" rules={[{ required: true, message: '请输入系统名称' }]}>
            <Input placeholder="AI Gateway" />
          </Form.Item>

          <Space wrap size="large" style={{ display: 'flex' }}>
            <Form.Item
              name="default_rate_limit"
              label="默认限流（次/分钟）"
              rules={[{ required: true, message: '请输入默认限流' }]}
            >
              <InputNumber min={1} style={{ width: 240 }} />
            </Form.Item>

            <Form.Item
              name="default_quota"
              label="默认月度配额（Token）"
              rules={[{ required: true, message: '请输入默认配额' }]}
            >
              <InputNumber min={1} style={{ width: 240 }} />
            </Form.Item>
          </Space>

          <Space wrap size="large" style={{ display: 'flex' }}>
            <Form.Item
              name="cost_alert_threshold"
              label="费用预警阈值（USD）"
              rules={[{ required: true, message: '请输入费用预警阈值' }]}
            >
              <InputNumber min={0} step={0.1} style={{ width: 240 }} />
            </Form.Item>

            <Form.Item
              name="audit_log_retention_days"
              label="审计日志保留天数"
              rules={[{ required: true, message: '请输入日志保留天数' }]}
            >
              <InputNumber min={1} style={{ width: 240 }} />
            </Form.Item>
          </Space>

          <Form.Item
            name="allowed_origins"
            label="允许跨域来源"
            rules={[{ required: true, message: '请至少填写一个来源地址' }]}
            extra="每行一个地址，例如 http://localhost:5173"
          >
            <Input.TextArea rows={5} placeholder={'http://localhost:3000\nhttp://localhost:5173'} />
          </Form.Item>

          <Form.Item name="maintenance_mode" label="维护模式" valuePropName="checked">
            <Switch checkedChildren="开启" unCheckedChildren="关闭" />
          </Form.Item>

          <Button type="primary" onClick={handleSubmit} loading={saving}>
            保存设置
          </Button>
        </Form>
      </Card>
    </Space>
  )
}
// AIGC END
