'use client'

import { useState } from 'react'
import { signIn } from 'next-auth/react'

export default function BotonLogin() {
  const [espera, setEspera] = useState(false)
  return (
    <button
      className="btn btn-primary login-btn"
      disabled={espera}
      onClick={() => {
        setEspera(true)
        signIn('google', { callbackUrl: '/' }).catch(() => setEspera(false))
      }}
    >
      {espera ? 'Abriendo Google…' : 'Entrar con Google'}
    </button>
  )
}
