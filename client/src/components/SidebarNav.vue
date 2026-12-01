<template>
  <div class="sidebar-wrapper">
    <div
      v-if="isMobile && drawerOpen"
      class="sidebar-backdrop"
      @click="closeDrawer"
    ></div>

    <aside
      id="app-sidebar"
      :class="['sidebar', { collapsed, 'drawer-open': drawerOpen, mobile: isMobile }]"
    >
      <nav :aria-label="t('nav.mainNavigation')">
        <ul class="nav-list">
          <li v-for="item in navItems" :key="item.path">
            <router-link
              :to="item.path"
              class="nav-link"
              :class="{ active: isActive(item.path) }"
              :title="collapsed ? t(item.labelKey) : null"
              :aria-label="collapsed ? t(item.labelKey) : null"
              :aria-current="isActive(item.path) ? 'page' : null"
            >
              <svg
                class="nav-icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                stroke-width="1.75"
                stroke-linecap="round"
                stroke-linejoin="round"
                aria-hidden="true"
              >
                <path v-for="d in item.paths" :key="d" :d="d" />
              </svg>
              <span class="nav-label">{{ t(item.labelKey) }}</span>
            </router-link>
          </li>
        </ul>
      </nav>

      <button
        v-if="!isMobile"
        type="button"
        class="collapse-toggle"
        :aria-expanded="String(!collapsed)"
        aria-controls="app-sidebar"
        :aria-label="collapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
        :title="collapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar')"
        @click="toggleCollapsed"
      >
        <svg
          class="nav-icon toggle-icon"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <!-- Chevrons point left when expanded, flipped via CSS when collapsed -->
          <path d="M11 17l-5-5 5-5" />
          <path d="M18 17l-5-5 5-5" />
        </svg>
        <span class="nav-label">{{ collapsed ? t('nav.expandSidebar') : t('nav.collapseSidebar') }}</span>
      </button>
    </aside>
  </div>
</template>

<script>
import { watch, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from '../composables/useI18n'
import { useSidebar } from '../composables/useSidebar'

export default {
  name: 'SidebarNav',
  setup() {
    const { t } = useI18n()
    const route = useRoute()
    const { collapsed, isMobile, drawerOpen, toggleCollapsed, closeDrawer } = useSidebar()

    // Each icon is a list of simple SVG path strings (24x24 grid)
    const navItems = [
      { path: '/', labelKey: 'nav.overview', paths: ['M3 3h7v9H3z', 'M14 3h7v5h-7z', 'M14 12h7v9h-7z', 'M3 16h7v5H3z'] },
      { path: '/inventory', labelKey: 'nav.inventory', paths: ['M21 8l-9-5-9 5v8l9 5 9-5z', 'M3 8l9 5 9-5', 'M12 13v8'] },
      { path: '/orders', labelKey: 'nav.orders', paths: ['M9 4h6v3H9z', 'M15 5h3a1 1 0 011 1v14a1 1 0 01-1 1H6a1 1 0 01-1-1V6a1 1 0 011-1h3', 'M9 12h6', 'M9 16h4'] },
      { path: '/spending', labelKey: 'nav.finance', paths: ['M12 2v20', 'M17 6.5C16 5 14.2 4.5 12 4.5c-2.8 0-4.5 1.2-4.5 3s1.7 2.6 4.5 3.2 4.5 1.4 4.5 3.3-1.7 3-4.5 3c-2.4 0-4.2-.7-5.2-2.2'] },
      { path: '/demand', labelKey: 'nav.demandForecast', paths: ['M3 17l6-6 4 4 8-8', 'M15 7h6v6'] },
      { path: '/restocking', labelKey: 'nav.restocking', paths: ['M20 11a8 8 0 00-14-4.9L4 8', 'M4 3v5h5', 'M4 13a8 8 0 0014 4.9L20 16', 'M20 21v-5h-5'] },
      { path: '/reports', labelKey: 'nav.reports', paths: ['M14 3H7a2 2 0 00-2 2v14a2 2 0 002 2h10a2 2 0 002-2V8z', 'M14 3v5h5', 'M9 13h6', 'M9 17h6'] }
    ]

    // Exact match only, so '/' is not active on every page (same as the old tabs)
    const isActive = (path) => route.path === path

    // Close the drawer after navigating
    watch(() => route.path, closeDrawer)

    const onKeydown = (e) => {
      if (e.key === 'Escape' && drawerOpen.value) closeDrawer()
    }
    onMounted(() => document.addEventListener('keydown', onKeydown))
    onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))

    return { t, navItems, isActive, collapsed, isMobile, drawerOpen, toggleCollapsed, closeDrawer }
  }
}
</script>

<style scoped>
/* Wrapper stretches full body height so the sticky sidebar has room to stick */
.sidebar-wrapper {
  flex-shrink: 0;
  display: flex;
}

.sidebar {
  position: sticky;
  top: 70px; /* matches header height */
  height: calc(100vh - 70px);
  width: 220px;
  background: #ffffff;
  border-right: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 0.75rem;
  overflow-x: hidden;
  overflow-y: auto;
  transition: width 0.2s ease;
}

.sidebar.collapsed {
  width: 64px;
}

.nav-list {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.nav-link,
.collapse-toggle {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  height: 40px;
  padding: 0 0.75rem;
  color: #64748b;
  text-decoration: none;
  font-family: inherit;
  font-weight: 500;
  font-size: 0.938rem;
  background: transparent;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
  transition: color 0.2s ease, background-color 0.2s ease;
}

.nav-link:hover,
.collapse-toggle:hover {
  color: #0f172a;
  background: #f1f5f9;
}

.nav-link.active {
  color: #2563eb;
  background: #eff6ff;
  box-shadow: inset 3px 0 0 #2563eb;
}

.nav-link:focus-visible,
.collapse-toggle:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

.nav-icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
}

.collapse-toggle {
  border-top: 1px solid #e2e8f0;
  border-radius: 0 0 6px 6px;
  margin-top: 0.75rem;
}

.toggle-icon {
  transition: transform 0.2s ease;
}

.sidebar.collapsed .toggle-icon {
  transform: rotate(180deg);
}

/* Icons-only: hide labels visually; links keep title/aria-label */
.sidebar.collapsed .nav-label {
  display: none;
}

.sidebar.collapsed .nav-link,
.sidebar.collapsed .collapse-toggle {
  padding: 0;
  justify-content: center;
}

.sidebar-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.4);
  z-index: 190;
}

/* Small screens: off-canvas drawer */
@media (max-width: 767px) {
  .sidebar-wrapper {
    /* Take no layout space; the drawer is fixed */
    width: 0;
  }

  .sidebar.mobile {
    position: fixed;
    top: 0;
    left: 0;
    height: 100vh;
    width: 240px;
    z-index: 200;
    transform: translateX(-100%);
    /* Delay hiding until the slide-out finishes */
    transition: transform 0.2s ease, visibility 0s linear 0.2s;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.15);
    visibility: hidden; /* keep hidden links out of the tab order */
  }

  .sidebar.mobile.drawer-open {
    transform: translateX(0);
    visibility: visible;
    transition: transform 0.2s ease, visibility 0s;
  }
}

@media (prefers-reduced-motion: reduce) {
  .sidebar,
  .sidebar.mobile,
  .toggle-icon,
  .nav-link,
  .collapse-toggle {
    transition: none;
  }
}
</style>
