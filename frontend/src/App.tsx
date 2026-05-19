import { BrowserRouter, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Layout, Menu, Typography } from 'antd'
import {
  AlertOutlined,
  AuditOutlined,
  BarChartOutlined,
  CloudServerOutlined,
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
import UpstreamAccounts from './pages/UpstreamAccounts'

const { Sider, Content, Footer } = Layout
const { Title } = Typography

const menuItems = [
  { key: '/', icon: <DashboardOutlined />, label: '仪表盘' },
  { key: '/models', icon: <RobotOutlined />, label: '模型管理' },
  { key: '/keys', icon: <KeyOutlined />, label: 'API Key' },
  // AIGC START
  { key: '/upstream-accounts', icon: <CloudServerOutlined />, label: '上游账号池' },
  // AIGC END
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
    <>
      <Layout className="app-shell" style={{ minHeight: '100vh' }}>
        <div className="app-shell__bg" />
        <div className="app-shell__bg app-shell__bg--secondary" />
        <div className="app-shell__grid" />
        <Sider breakpoint="lg" collapsedWidth={72} className="app-sider">
          <div className="app-logo">
            <div className="app-logo__mark">AG</div>
            <div className="app-logo__text">
              <Title level={4} style={{ color: '#58f3ff', margin: 0 }}>
                AI Gateway
              </Title>
              <div className="app-logo__subtext">Gateway System</div>
            </div>
          </div>
          <Menu
            theme="dark"
            mode="inline"
            selectedKeys={[selectedKey]}
            items={menuItems}
            onClick={({ key }) => navigate(key)}
            className="app-menu"
          />
        </Sider>
        <Layout className="app-main">
          <Content className="app-content">
            <div className="app-content__beam" />
            <div className="app-content__noise" />
            <Routes>
              <Route path="/" element={<Dashboard />} />
              <Route path="/models" element={<Models />} />
              <Route path="/keys" element={<ApiKeys />} />
              <Route path="/upstream-accounts" element={<UpstreamAccounts />} />
              <Route path="/routes" element={<Routes_ />} />
              <Route path="/usage" element={<Usage />} />
              <Route path="/playground" element={<Playground />} />
              <Route path="/monitoring" element={<Monitoring />} />
              <Route path="/audit" element={<AuditLogs />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </Content>
          <Footer className="app-footer">
            <span className="app-footer__brand">AI Gateway System</span>
            <span className="app-footer__divider">|</span>
            <span>© 2026 AI Gateway System | 作者：@by2017 | 版权所有</span>
          </Footer>
        </Layout>
      </Layout>
    </>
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
