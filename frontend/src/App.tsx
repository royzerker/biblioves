import { Route, Routes } from 'react-router-dom'
import { AppLayout } from '@/components/app/app-layout'
import Panel from '@/pages/panel'
import Catalogo from '@/pages/catalogo'
import Prestamos from '@/pages/prestamos'
import Devoluciones from '@/pages/devoluciones'
import Vencidos from '@/pages/vencidos'
import Lectores from '@/pages/lectores'

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route index element={<Panel />} />
        <Route path="catalogo" element={<Catalogo />} />
        <Route path="prestamos" element={<Prestamos />} />
        <Route path="devoluciones" element={<Devoluciones />} />
        <Route path="vencidos" element={<Vencidos />} />
        <Route path="lectores" element={<Lectores />} />
        <Route path="*" element={<Panel />} />
      </Route>
    </Routes>
  )
}
