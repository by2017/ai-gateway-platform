import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Layout, Menu, Typography } from 'antd'
import {
  AlertOutlined,
  AuditOutlined,
  BarChartOutlined,
  CodeOutlined,
  DashboardOutlined,
  KeyOutlined,
  RobotOutlined,
  SettingOutlined,
  SwapOutlined,
} from '@ant-design/icons'
import Dashboard from './pages/Dashboard'
import Models from './pages/Models'
import ApiKeys from './pages/ApiKeys'
import Routes_ from './pages/Routes'
import Usage from './pages/Usage'
import AuditLogs from './pages/AuditLogs'
import Monitoring from './pages/Monitoring'
import Settings from './pages/Settings'
import Playground from './pages/Playground'

const { Header, Sider, Content, Footer } = Layout
const { Title } = Typography

const menuItems = [
  { key: '/', icon: <DashboardOutlined />, label: '仪表盘' },
  { key: '/models', icon: <RobotOutlined />, label: '模型管理' },
  { key: '/keys', icon: <KeyOutlined />, label: 'API Key' },
  { key: '/routes', icon: <SwapOutlined />, label: '路由配置' },
  { key: '/usage', icon: <BarChartOutlined />, label: '用量统计' },
  { key: '/playground', icon: <CodeOutlined />, label: 'API 调试' },
  { key: '/monitoring', icon: <AlertOutlined />, label: '监控告警' },
  { key: '/audit', icon: <AuditOutlined />, label: '审计日志' },
  { key: '/settings', icon: <SettingOutlined />, label: '系统设置' },
]

// AIGC START
function AppShell() {
  const location = useLocation()
  const navigate = useNavigate()

  const selectedKey =
    menuItems.find((item) => location.pathname === item.key || location.pathname.startsWith(`${item.key}/`))?.key || '/'

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider breakpoint="lg" collapsedWidth={72} style={{ background: '#1a1a2e' }}>
        <div style={{ padding: '16px', textAlign: 'center' }}>
          <Title level={4} style={{ color: '#1677ff', margin: 0 }}>
            AI Gateway
          </Title>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selectedKey]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ background: 'transparent' }}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            background: '#1a1a2e',
            padding: '0 24px',
            display: 'flex',
            alignItems: 'center',
            borderBottom: '1px solid #333',
          }}
        >
          <Title level={4} style={{ color: '#fff', margin: 0 }}>
            AI 中转站管理控制台
          </Title>
        </Header>
        <Content style={{ margin: '24px', padding: '24px', background: '#1a1a2e', borderRadius: 12, minHeight: 360 }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/models" element={<Models />} />
            <Route path="/keys" element={<ApiKeys />} />
            <Route path="/routes" element={<Routes_ />} />
            <Route path="/usage" element={<Usage />} />
            <Route path="/playground" element={<Playground />} />
            <Route path="/monitoring" element={<Monitoring />} />
            <Route path="/audit" element={<AuditLogs />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Content>
        {/* AIGC START */}
        <Footer
          style={{
            textAlign: 'center',
            background: 'transparent',
            color: '#8c8c8c',
            padding: '0 24px 24px',
          }}
        >
          © 2026 AI中转站系统 | 作者：@by2017 | 版权所有
        </Footer>
        {/* AIGC END */}
      </Layout>
    </Layout>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  )
}
// AIGC END
