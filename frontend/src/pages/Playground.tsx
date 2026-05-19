// AIGC START
import { useState } from 'react'
import { Alert, Button, Card, Form, Input, Space, Tabs, Tag, Typography, message } from 'antd'
import {
  proxyChatCompletions,
  proxyCompletions,
  proxyEmbeddings,
  proxyImageGenerations,
  proxyModels,
} from '../api'

const { Title, Paragraph, Text } = Typography

export default function Playground() {
  const [apiKey, setApiKey] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [completionLoading, setCompletionLoading] = useState(false)
  const [embeddingLoading, setEmbeddingLoading] = useState(false)
  const [imageLoading, setImageLoading] = useState(false)
  const [modelsLoading, setModelsLoading] = useState(false)
  const [result, setResult] = useState<string>('')

  const requireApiKey = () => {
    if (!apiKey.trim()) {
      message.warning('请先输入 API Key')
      return false
    }
    return true
  }

  const runChat = async (values: { model: string; content: string }) => {
    if (!requireApiKey()) return
    setChatLoading(true)
    try {
      const res = await proxyChatCompletions(
        {
          model: values.model,
          messages: [{ role: 'user', content: values.content }],
        },
        { apiKey },
      )
      setResult(JSON.stringify(res.data, null, 2))
    } catch (error: any) {
      setResult(JSON.stringify(error?.response?.data || { message: error.message }, null, 2))
    } finally {
      setChatLoading(false)
    }
  }

  const runCompletion = async (values: { model: string; prompt: string }) => {
    if (!requireApiKey()) return
    setCompletionLoading(true)
    try {
      const res = await proxyCompletions(
        {
          model: values.model,
          prompt: values.prompt,
        },
        { apiKey },
      )
      setResult(JSON.stringify(res.data, null, 2))
    } catch (error: any) {
      setResult(JSON.stringify(error?.response?.data || { message: error.message }, null, 2))
    } finally {
      setCompletionLoading(false)
    }
  }

  const runEmbedding = async (values: { model: string; input: string }) => {
    if (!requireApiKey()) return
    setEmbeddingLoading(true)
    try {
      const res = await proxyEmbeddings(
        {
          model: values.model,
          input: values.input,
        },
        { apiKey },
      )
      setResult(JSON.stringify(res.data, null, 2))
    } catch (error: any) {
      setResult(JSON.stringify(error?.response?.data || { message: error.message }, null, 2))
    } finally {
      setEmbeddingLoading(false)
    }
  }

  const runImage = async (values: { model: string; prompt: string }) => {
    if (!requireApiKey()) return
    setImageLoading(true)
    try {
      const res = await proxyImageGenerations(
        {
          model: values.model,
          prompt: values.prompt,
        },
        { apiKey },
      )
      setResult(JSON.stringify(res.data, null, 2))
    } catch (error: any) {
      setResult(JSON.stringify(error?.response?.data || { message: error.message }, null, 2))
    } finally {
      setImageLoading(false)
    }
  }

  const runModels = async () => {
    if (!requireApiKey()) return
    setModelsLoading(true)
    try {
      const res = await proxyModels({ apiKey })
      setResult(JSON.stringify(res.data, null, 2))
    } catch (error: any) {
      setResult(JSON.stringify(error?.response?.data || { message: error.message }, null, 2))
    } finally {
      setModelsLoading(false)
    }
  }

  return (
    <Space direction="vertical" size="large" style={{ display: 'flex' }}>
      <Card className="page-hero">
        <div className="page-hero__eyebrow">PROTOCOL SANDBOX</div>
        <div className="page-hero__content">
          <div>
            <Title level={3} style={{ color: '#fff', marginBottom: 8 }}>
              API 调试
            </Title>
            <div className="page-hero__description">
              直接在前端测试统一代理接口，快速验证 Chat、Completion、Embedding、Image 等能力是否可用。
            </div>
          </div>
          <Space wrap size={[12, 12]}>
            <Tag color="cyan">OpenAI Compatible</Tag>
            <Tag color="purple">调试沙箱</Tag>
            <Tag color="green">即时响应</Tag>
          </Space>
        </div>
      </Card>

      <Card className="control-panel">
        <Form layout="vertical">
          <Form.Item label="API Key" required>
            <Input.Password
              value={apiKey}
              onChange={(event) => setApiKey(event.target.value)}
              placeholder="输入在 API Key 管理页创建的 sk- 开头密钥"
            />
          </Form.Item>
        </Form>
        <Alert
          type="info"
          showIcon
          message="说明"
          description="不同模型支持的能力不同。图片、Embedding 接口通常需要选择具备对应能力的模型。"
        />
      </Card>

      <Card className="control-panel">
        <Tabs
          items={[
            {
              key: 'chat',
              label: 'Chat',
              children: (
                <Form layout="vertical" onFinish={runChat}>
                  <Form.Item name="model" label="模型" initialValue="gpt-4o" rules={[{ required: true }]}>
                    <Input />
                  </Form.Item>
                  <Form.Item name="content" label="内容" rules={[{ required: true }]}>
                    <Input.TextArea rows={4} placeholder="写一段产品介绍" />
                  </Form.Item>
                  <Button type="primary" htmlType="submit" loading={chatLoading}>
                    调用 Chat Completions
                  </Button>
                </Form>
              ),
            },
            {
              key: 'completion',
              label: 'Completion',
              children: (
                <Form layout="vertical" onFinish={runCompletion}>
                  <Form.Item name="model" label="模型" initialValue="gpt-4o-mini" rules={[{ required: true }]}>
                    <Input />
                  </Form.Item>
                  <Form.Item name="prompt" label="Prompt" rules={[{ required: true }]}>
                    <Input.TextArea rows={4} placeholder="请续写以下内容：" />
                  </Form.Item>
                  <Button type="primary" htmlType="submit" loading={completionLoading}>
                    调用 Completions
                  </Button>
                </Form>
              ),
            },
            {
              key: 'embedding',
              label: 'Embedding',
              children: (
                <Form layout="vertical" onFinish={runEmbedding}>
                  <Form.Item name="model" label="模型" initialValue="text-embedding-3-small" rules={[{ required: true }]}>
                    <Input />
                  </Form.Item>
                  <Form.Item name="input" label="输入文本" rules={[{ required: true }]}>
                    <Input.TextArea rows={4} placeholder="向量化这段文本" />
                  </Form.Item>
                  <Button type="primary" htmlType="submit" loading={embeddingLoading}>
                    调用 Embeddings
                  </Button>
                </Form>
              ),
            },
            {
              key: 'image',
              label: 'Image',
              children: (
                <Form layout="vertical" onFinish={runImage}>
                  <Form.Item name="model" label="模型" initialValue="gpt-image-1" rules={[{ required: true }]}>
                    <Input />
                  </Form.Item>
                  <Form.Item name="prompt" label="图片提示词" rules={[{ required: true }]}>
                    <Input.TextArea rows={4} placeholder="一个赛博朋克风格的 AI 中转站后台主页插画" />
                  </Form.Item>
                  <Space>
                    <Button type="primary" htmlType="submit" loading={imageLoading}>
                      调用 Images
                    </Button>
                    <Button onClick={runModels} loading={modelsLoading}>
                      查询可用模型
                    </Button>
                  </Space>
                </Form>
              ),
            },
          ]}
        />
      </Card>

      <Card title={<span style={{ color: '#fff' }}>响应结果</span>} className="table-panel">
        <Paragraph>
          <pre className="code-panel" style={{ whiteSpace: 'pre-wrap', wordBreak: 'break-word', margin: 0 }}>{result || '暂未执行请求'}</pre>
        </Paragraph>
      </Card>
    </Space>
  )
}
// AIGC END
