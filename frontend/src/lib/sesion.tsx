import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { api, configurarSesion, type Cuenta, type Rol } from './api'

const CLAVE = 'biblioves.sesion'

interface SesionCtx {
  cuenta: Cuenta | null
  ingresar: (usuario: string, clave: string) => Promise<Cuenta>
  salir: () => void
}

const Ctx = createContext<SesionCtx | null>(null)

function leerGuardada(): { token: string; cuenta: Cuenta } | null {
  try {
    return JSON.parse(localStorage.getItem(CLAVE) ?? 'null')
  } catch {
    return null
  }
}

export function SesionProvider({ children }: { children: ReactNode }) {
  const qc = useQueryClient()
  const [cuenta, setCuenta] = useState<Cuenta | null>(() => {
    const g = leerGuardada()
    configurarSesion(g?.token ?? null)
    return g?.cuenta ?? null
  })

  const salir = useCallback(() => {
    localStorage.removeItem(CLAVE)
    configurarSesion(null)
    setCuenta(null)
    qc.clear()
  }, [qc])

  configurarSesion(leerGuardada()?.token ?? null, salir)

  const ingresar = useCallback(async (usuario: string, clave: string) => {
    const s = await api.ingresar(usuario, clave)
    localStorage.setItem(CLAVE, JSON.stringify(s))
    configurarSesion(s.token)
    setCuenta(s.cuenta)
    return s.cuenta
  }, [])

  const valor = useMemo(() => ({ cuenta, ingresar, salir }), [cuenta, ingresar, salir])
  return <Ctx.Provider value={valor}>{children}</Ctx.Provider>
}

export function useSesion() {
  const ctx = useContext(Ctx)
  if (!ctx) throw new Error('useSesion fuera de SesionProvider')
  return ctx
}

export const esPersonal = (rol?: Rol) => rol === 'ADMIN' || rol === 'BIBLIOTECARIO'
export const inicioDe = (rol: Rol) => (rol === 'LECTOR' ? '/my-account' : '/app')

export const NOMBRE_ROL: Record<Rol, string> = { ADMIN: 'Administrador', BIBLIOTECARIO: 'Bibliotecario', LECTOR: 'Lector' }

export function Protegida({ roles, children }: { roles: Rol[]; children: ReactNode }) {
  const { cuenta } = useSesion()
  const { pathname } = useLocation()
  if (!cuenta) return <Navigate to="/login" replace state={{ desde: pathname }} />
  if (!roles.includes(cuenta.rol)) return <Navigate to={inicioDe(cuenta.rol)} replace />
  return children
}
