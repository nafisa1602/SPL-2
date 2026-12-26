import { Link, Navigate, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import type { CurrentUser } from './auth'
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
    'Materials',
    'Styles & BOM',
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
    'Materials',
    'Styles & BOM',
    'Orders',
    'Costing',
    'Quotations',
    'Shipments',
    'Cost reports',
    'Forecasts',
  ],
  store_officer: ['Overview', 'Materials', 'Purchase orders', 'Stock'],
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
  const menu = menuByRole[user.role] ?? ['Overview']
  const roleName = roleNames[user.role] ?? user.role.replaceAll('_', ' ')
  const activePage = menu.find((item) => pagePath(item) === location.pathname) ?? 'Overview'
  const isOverview = activePage === 'Overview'

  return (
    <div className="min-h-screen bg-slate-100 text-slate-900 lg:flex">
      <aside className="hidden w-64 shrink-0 flex-col border-r border-slate-200 bg-white lg:flex">
        <div className="border-b border-slate-100 px-6 py-6">
          <Brand />
        </div>
        <nav aria-label="Main navigation" className="flex-1 space-y-1 overflow-y-auto px-3 py-5">
          <p className="mb-3 px-3 text-xs font-semibold uppercase tracking-[0.16em] text-slate-400">Workspace</p>
          {menu.map((item) => <NavButton key={item} item={item} />)}
        </nav>
        <div className="border-t border-slate-100 px-5 py-4">
          <p className="truncate text-sm font-medium text-slate-800">{user.name}</p>
          <p className="truncate text-xs text-slate-500">{roleName}</p>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="border-b border-slate-200 bg-white">
          <div className="flex min-h-16 items-center justify-between gap-4 px-5 sm:px-8">
            <div className="lg:hidden"><Brand compact /></div>
            <div className="hidden min-w-0 lg:block">
              <p className="truncate text-sm font-medium text-slate-800">{user.name}</p>
              <p className="text-xs text-slate-500">{roleName}</p>
            </div>
            <button
              className="rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50 focus:outline-none focus:ring-4 focus:ring-slate-200"
              onClick={onLogout}
              type="button"
            >
              Log out
            </button>
          </div>
          <nav aria-label="Main navigation" className="border-t border-slate-100 px-4 py-2 lg:hidden">
            <div className="flex gap-1 overflow-x-auto pb-1">
              {menu.map((item) => <NavButton key={item} item={item} compact />)}
            </div>
          </nav>
        </header>

        <main className="mx-auto max-w-6xl px-5 py-8 sm:px-8 sm:py-10">
          <div className="mb-7">
            <p className="text-sm font-medium text-teal-700">{isOverview ? 'Your workspace' : roleName}</p>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight sm:text-3xl">
              {isOverview ? `Welcome, ${user.name.split(' ')[0]}` : activePage}
            </h1>
            <p className="mt-2 text-sm text-slate-600">
              {isOverview
                ? `Signed in as ${roleName}. Your navigation is tailored to this role.`
                : activePage === 'Users' && user.role === 'administrator'
                  ? 'Create staff accounts and assign their system roles.'
                  : `${activePage} is ready for its feature screen.`}
            </p>
          </div>

          <Routes>
            {menu.map((page) => (
              <Route
                element={page === 'Overview'
                  ? <Overview user={user} menu={menu} />
                  : page === 'Users' && user.role === 'administrator'
                    ? <UserManagement />
                    : <PlaceholderPage page={page} />}
                key={page}
                path={pagePath(page)}
              />
            ))}
            <Route element={<Navigate replace to="/" />} path="*" />
          </Routes>
        </main>
      </div>
    </div>
  )
}

function Overview({ user, menu }: { user: CurrentUser; menu: string[] }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
      <p className="text-sm font-semibold text-slate-900">Cost Runner workspace</p>
      <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-600">
        Choose a section from the menu to continue. Feature screens will appear here as the project modules are built.
      </p>
      <div className="mt-6 flex flex-wrap gap-2">
        {menu.filter((item) => item !== 'Overview').slice(0, 4).map((item) => (
          <Link
            className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700 transition hover:border-teal-300 hover:bg-teal-50 hover:text-teal-800"
            key={item}
            to={pagePath(item)}
          >
            {item}
          </Link>
        ))}
      </div>
      <p className="mt-5 text-xs text-slate-500">Signed in as {user.name}.</p>
    </section>
  )
}

function PlaceholderPage({ page }: { page: string }) {
  return (
    <section className="rounded-2xl border border-dashed border-slate-300 bg-white px-6 py-12 text-center shadow-sm sm:px-10">
      <div className="mx-auto grid size-11 place-items-center rounded-xl bg-teal-50 text-lg font-semibold text-teal-700" aria-hidden="true">
        {page.charAt(0)}
      </div>
      <h2 className="mt-4 text-lg font-semibold">{page}</h2>
      <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-slate-600">
        This section is included in your role’s menu. Its working screen will be added with the corresponding project feature.
      </p>
      <Link
        className="mt-6 inline-flex rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 transition hover:bg-slate-50"
        to="/"
      >
        Back to overview
      </Link>
    </section>
  )
}

function NavButton({ item, compact = false }: { item: string; compact?: boolean }) {
  return (
    <NavLink
      className={({ isActive }) => compact
        ? `shrink-0 rounded-lg px-3 py-2 text-sm font-medium transition ${isActive ? 'bg-teal-50 text-teal-800' : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'}`
        : `flex w-full items-center rounded-lg px-3 py-2.5 text-left text-sm font-medium transition ${isActive ? 'bg-teal-50 text-teal-800' : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'}`}
      end
      to={pagePath(item)}
    >
      {item}
    </NavLink>
  )
}

function Brand({ compact = false }: { compact?: boolean }) {
  return (
    <div className={compact ? 'min-w-0' : ''}>
      <p className="text-sm font-semibold uppercase tracking-[0.18em] text-teal-700">Cost Runner</p>
      {!compact && <p className="mt-1 text-xs text-slate-500">Garment costing and order tracking</p>}
    </div>
  )
}
