import { Route, Routes } from 'react-router-dom'
import { AppLayout } from '@/components/app/app-layout'
import { Protegida } from '@/lib/sesion'
import Inicio from '@/pages/inicio'
import Ingresar from '@/pages/ingresar'
import MiCuenta from '@/pages/mi-cuenta'
import Panel from '@/pages/panel'
import Catalogo from '@/pages/catalogo'
import Prestamos from '@/pages/prestamos'
import Devoluciones from '@/pages/devoluciones'
import Vencidos from '@/pages/vencidos'
import Lectores from '@/pages/lectores'
import Cuentas from '@/pages/cuentas'

export default function App() {
  return (
    <Routes>
      <Route index element={<Inicio />} />
      <Route path="login" element={<Ingresar />} />
      <Route path="my-account" element={<Protegida roles={['LECTOR']}><MiCuenta /></Protegida>} />
      <Route path="app" element={<Protegida roles={['ADMIN', 'BIBLIOTECARIO']}><AppLayout /></Protegida>}>
        <Route index element={<Panel />} />
        <Route path="catalog" element={<Catalogo />} />
        <Route path="loans" element={<Prestamos />} />
        <Route path="returns" element={<Devoluciones />} />
        <Route path="overdue" element={<Vencidos />} />
        <Route path="readers" element={<Lectores />} />
        <Route path="accounts" element={<Protegida roles={['ADMIN']}><Cuentas /></Protegida>} />
        <Route path="*" element={<Panel />} />
      </Route>
      <Route path="*" element={<Inicio />} />
    </Routes>
  )
}
