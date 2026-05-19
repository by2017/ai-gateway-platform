import React from 'react'
import ReactDOM from 'react-dom/client'
import { ConfigProvider, theme } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import App from './App'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ConfigProvider
      locale={zhCN}
      theme={{
        algorithm: theme.darkAlgorithm,
        // AIGC START
        token: {
          colorPrimary: '#58f3ff',
          colorInfo: '#58f3ff',
          colorSuccess: '#45f7a1',
          colorWarning: '#ffcf5a',
          colorError: '#ff6b8a',
          colorTextBase: '#e9f7ff',
          colorBgBase: '#08111f',
          colorBgLayout: '#07101d',
          colorBgContainer: '#0f1b31',
          colorBorder: '#24486d',
          colorSplit: 'rgba(88, 243, 255, 0.14)',
          borderRadius: 14,
          borderRadiusLG: 20,
          boxShadow: '0 20px 60px rgba(2, 12, 27, 0.55)',
          fontSize: 14,
        },
        components: {
          Layout: {
            headerBg: 'rgba(9, 19, 36, 0.72)',
            siderBg: 'rgba(6, 15, 28, 0.88)',
            bodyBg: '#07101d',
            footerBg: 'transparent',
          },
          Menu: {
            darkItemBg: 'transparent',
            darkSubMenuItemBg: 'transparent',
            darkItemColor: 'rgba(210, 237, 255, 0.72)',
            darkItemHoverColor: '#ffffff',
            darkItemSelectedBg: 'linear-gradient(90deg, rgba(88, 243, 255, 0.2), rgba(124, 109, 255, 0.22))',
            darkItemSelectedColor: '#ffffff',
            itemBorderRadius: 12,
          },
          Card: {
            colorBgContainer: 'rgba(12, 26, 46, 0.76)',
            colorBorderSecondary: 'rgba(88, 243, 255, 0.16)',
            boxShadowTertiary: '0 18px 40px rgba(3, 10, 24, 0.45)',
          },
          Table: {
            headerBg: 'rgba(88, 243, 255, 0.08)',
            headerColor: '#dffbff',
            rowHoverBg: 'rgba(88, 243, 255, 0.06)',
            borderColor: 'rgba(88, 243, 255, 0.12)',
            colorBgContainer: 'transparent',
          },
          Button: {
            borderRadius: 12,
            controlHeight: 38,
            defaultBg: 'rgba(255, 255, 255, 0.03)',
            defaultBorderColor: 'rgba(88, 243, 255, 0.2)',
            defaultColor: '#e9f7ff',
            primaryShadow: '0 0 24px rgba(88, 243, 255, 0.25)',
          },
          Input: {
            activeBorderColor: '#58f3ff',
            hoverBorderColor: '#7c6dff',
            colorBgContainer: 'rgba(4, 14, 27, 0.86)',
          },
          InputNumber: {
            activeBorderColor: '#58f3ff',
            hoverBorderColor: '#7c6dff',
            colorBgContainer: 'rgba(4, 14, 27, 0.86)',
          },
          Select: {
            optionSelectedBg: 'rgba(88, 243, 255, 0.12)',
            selectorBg: 'rgba(4, 14, 27, 0.86)',
            colorBgElevated: '#0d1a2f',
          },
          Tabs: {
            itemColor: 'rgba(210, 237, 255, 0.7)',
            itemSelectedColor: '#58f3ff',
            itemHoverColor: '#b0fbff',
            inkBarColor: '#58f3ff',
          },
          Modal: {
            contentBg: '#0d172a',
            headerBg: '#0d172a',
            titleColor: '#effcff',
          },
          Tag: {
            defaultBg: 'rgba(88, 243, 255, 0.12)',
            defaultColor: '#c6fbff',
          },
        },
        // AIGC END
      }}
    >
      <App />
    </ConfigProvider>
  </React.StrictMode>,
)
