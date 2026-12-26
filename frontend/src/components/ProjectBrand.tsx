import { ShieldCheck } from 'lucide-react'
import { Link } from 'react-router-dom'

export function ProjectBrand() {
  return (
    <Link aria-label="Cost Runner workspace home" className="brand-lockup" to="/">
      <span aria-hidden="true" className="brand-seal">
        <ShieldCheck size={20} strokeWidth={2.2} />
      </span>
      <span className="brand-copy">
        <span className="brand-title">Cost Runner</span>
        <span className="brand-tagline">Garment costing &amp; order tracking</span>
      </span>
    </Link>
  )
}
