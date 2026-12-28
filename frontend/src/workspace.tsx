import { useEffect, useState } from 'react'
import { LogOut, Menu, X } from 'lucide-react'
import { Link, Navigate, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import type { CurrentUser } from './auth'
import { ProjectBrand } from './components/ProjectBrand'
import { BasicRecordsPage } from './basic-records'
import { AuditTrail } from './audit-trail'
import { CostingPage } from './costing-sheet'
import { OrderManagement } from './order-management'
import { UserManagement } from './user-management'

type WorkspaceProps = {
  user: CurrentUser
  onLogout: () => void
}

const menuByRole: Record<string, string[]> = {
  administrator: [
    'Overview',
    'Users',
    'Audit trail',
    'Clients',
    'Suppliers',
    'Units',
    'Materials',
    'Styles & BOM',
    'Production lines',
    'Orders',
    'Purchase orders',
    'Stock',
    'Production',
    'Shipments',
    'Rates & forecasts',
  ],
  management: ['Overview', 'Orders', 'Costing', 'Production', 'Shipments', 'Cost reports', 'Audit trail', 'Forecasts'],
  merchandiser: [
    'Overview',
    'Clients',
    'Suppliers',
    'Units',
    'Materials',
    'Styles & BOM',
    'Orders',
    'Costing',
    'Quotations',
    'Shipments',
    'Cost reports',
    'Forecasts',
  ],
  store_officer: ['Overview', 'Units', 'Materials', 'Purchase orders', 'Stock'],
  production_officer: ['Overview', 'Orders', 'Production', 'Production lines'],
  commercial_officer: [
    'Overview',
    'Purchase orders',
    'Letters of credit',
    'Sales contracts',
    'Shipments',
    'Commercial documents',
    'HS codes',
  ],
  accountant: ['Overview', 'Costing', 'Payments', 'Rates', 'Overhead', 'Incidents', 'Cost reports', 'Forecasts'],
  client: ['Overview', 'Order requests', 'Quotations', 'My orders', 'Shipments'],
}

const roleNames: Record<string, string> = {
  administrator: 'Administrator',
  management: 'Management',
  merchandiser: 'Merchandiser',
  store_officer: 'Store officer',
  production_officer: 'Production officer',
  commercial_officer: 'Commercial officer',
  accountant: 'Accountant',
  client: 'Client',
}

function pagePath(page: string) {
  if (page === 'Overview') return '/'
  return `/${page
    .toLowerCase()
    .replaceAll('&', 'and')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/(^-|-$)/g, '')}`
}

export function Workspace({ user, onLogout }: WorkspaceProps) {
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const menu = menuByRole[user.role] ?? ['Overview']
  const roleName = roleNames[user.role] ?? user.role.replaceAll('_', ' ')
  const activePage = menu.find((item) => pagePath(item) === location.pathname) ?? 'Overview'
  const isOverview = activePage === 'Overview'

  useEffect(() => setMenuOpen(false), [location.pathname])

  return (
    <div className="app-shell workspace-shell">
      <header className="topbar workspace-topbar">
        <div className="topbar-inner workspace-topbar-inner">
          <ProjectBrand />
          <nav aria-label="Workspace navigation" className="workspace-nav">
            <button
              aria-expanded={menuOpen}
              className="home-nav-menu-btn workspace-menu-button"
              onClick={() => setMenuOpen((open) => !open)}
              type="button"
            >
              {menuOpen ? <X aria-hidden="true" size={16} /> : <Menu aria-hidden="true" size={16} />}
              Menu
            </button>
            {menuOpen && (
              <div className="workspace-menu-panel">
                <div className="workspace-menu-heading">
                  <span className="eyebrow">Workspace index</span>
                  <span className="ink-stamp ink-stamp--teal">{roleName}</span>
                </div>
                <div className="workspace-menu-grid">
                  {menu.map((page) => (
                    <NavLink
                      className={({ isActive }) => `workspace-menu-link${isActive ? ' is-current' : ''}`}
                      key={page}
                      onClick={() => setMenuOpen(false)}
                      to={pagePath(page)}
                    >
                      {page}
                    </NavLink>
                  ))}
                </div>
              </div>
            )}
          </nav>
          <div className="topbar-controls workspace-controls">
            <div className="workspace-account-copy">
              <strong>{user.name}</strong>
              <span>{roleName}</span>
            </div>
            <button className="btn-secondary workspace-signout" onClick={onLogout} type="button">
              <LogOut aria-hidden="true" size={15} />
              Log out
            </button>
          </div>
        </div>
      </header>

      <section className="page-header workspace-page-header">
        <div className="home-wrap">
          <span className="eyebrow">{isOverview ? 'Garment costing workspace' : roleName}</span>
          <h1 className="page-title">{isOverview ? `Welcome, ${user.name.split(' ')[0]}` : activePage}</h1>
          <p className="section-intro">
            {isOverview
              ? `Your ${roleName.toLowerCase()} workspace is ready. Choose a paper trail to continue.`
              : activePage === 'Users' && user.role === 'administrator'
                ? 'Create staff accounts and assign their system roles.'
                : `${activePage} workspace`}
          </p>
        </div>
      </section>

      <main className="main-container workspace-main">
        <Routes>
          {menu.map((page) => (
            <Route
              element={page === 'Overview'
                ? <Overview user={user} menu={menu} />
                : page === 'Users' && user.role === 'administrator'
                  ? <UserManagement currentUserId={user.id} />
                  : page === 'Audit trail'
                    ? <AuditTrail />
                  : page === 'Orders'
                    ? <OrderManagement canCreate={user.role === 'administrator' || user.role === 'merchandiser'} role={user.role} />
                  : page === 'Costing'
                    ? <CostingPage canPrepare={user.role === 'merchandiser'} />
                  : ['Clients', 'Suppliers', 'Units', 'Materials', 'Styles & BOM', 'Production lines'].includes(page)
                    ? <BasicRecordsPage page={pagePath(page).slice(1)} />
                  : <PlaceholderPage page={page} />}
              key={page}
              path={pagePath(page)}
            />
          ))}
          <Route element={<Navigate replace to="/" />} path="*" />
        </Routes>
      </main>

      <footer className="home-footer workspace-footer">
        <div className="home-wrap workspace-footer-inner">
          <span>Cost Runner · SPL-2</span>
          <span>Order costing, on paper and in practice.</span>
        </div>
      </footer>
    </div>
  )
}

function Overview({ user, menu }: { user: CurrentUser; menu: string[] }) {
  const pages = menu.filter((item) => item !== 'Overview')
  return (
    <div className="workspace-overview">
      <section className="paper-sheet workspace-welcome">
        <span className="ink-stamp ink-stamp--teal">Role desk · {roleNames[user.role] ?? user.role}</span>
        <h2 className="font-serif">A clear view of every order.</h2>
        <p>
          Your role-specific sections are collected here. Open a section to continue; its feature screen will arrive with that project module.
        </p>
        <div className="workspace-welcome-foot">
          <span className="font-mono">USER / {user.email}</span>
          <span className="workspace-welcome-mark">CR</span>
        </div>
      </section>

      <div className="workspace-section-head">
        <div>
          <span className="eyebrow">The file cabinet</span>
          <h2 className="font-serif">Your sections</h2>
        </div>
        <span className="ink-stamp ink-stamp--amber">{String(pages.length).padStart(2, '0')} files</span>
      </div>
      <div className="workspace-shortcut-grid">
        {pages.map((page, index) => (
          <Link className="workspace-shortcut paper-sheet" key={page} to={pagePath(page)}>
            <span className="workspace-shortcut-index font-mono">{String(index + 1).padStart(2, '0')}</span>
            <h3 className="font-serif">{page}</h3>
            <span className="workspace-shortcut-open">Open section <span aria-hidden="true">→</span></span>
          </Link>
        ))}
      </div>
    </div>
  )
}

function PlaceholderPage({ page }: { page: string }) {
  return (
    <section className="paper-sheet workspace-placeholder">
      <span className="ink-stamp ink-stamp--amber">Filed for development</span>
      <h2 className="font-serif">{page}</h2>
      <p>This section is in your role’s workspace. Its working screen will be added with the corresponding project feature.</p>
      <Link className="btn-secondary" to="/">Back to overview</Link>
    </section>
  )
}
