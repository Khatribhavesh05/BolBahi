import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import Assistant from './pages/Assistant.jsx'
import Home from './pages/Home.jsx'
import Saved from './pages/Saved.jsx'
import Help from './pages/Help.jsx'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Home />} />
        <Route path="/read" element={<Assistant />} />
        <Route path="/saved" element={<Saved />} />
        <Route path="/help" element={<Help />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
