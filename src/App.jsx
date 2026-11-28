import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import Assistant from './pages/Assistant.jsx'
import Help from './pages/Help.jsx'
import Home from './pages/Home.jsx'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/assistant" element={<Assistant />} />
        <Route path="/help" element={<Help />} />
        <Route path="*" element={<Home />} />
      </Route>
    </Routes>
  )
}
