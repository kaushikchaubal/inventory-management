import { ref, computed } from 'vue'

// Breakpoints (px): below MOBILE_MAX the sidebar is an off-canvas drawer;
// from MOBILE_MAX to TABLET_MAX it defaults to icons-only.
export const MOBILE_MAX = 767
export const TABLET_MAX = 1023
const STORAGE_KEY = 'sidebar-collapsed'

// Storage can throw (private mode, blocked cookies), so guard every access.
const readPref = () => {
  try {
    const v = window.localStorage.getItem(STORAGE_KEY)
    return v === 'true' ? true : v === 'false' ? false : null
  } catch (e) {
    return null
  }
}

const writePref = (value) => {
  try {
    window.localStorage.setItem(STORAGE_KEY, String(value))
  } catch (e) {
    // Ignore: preference simply won't persist
  }
}

// Module-level state so the header hamburger and the sidebar share it
const userPref = ref(readPref()) // null = no saved preference
const isMobile = ref(false)
const isTablet = ref(false)
const drawerOpen = ref(false)
let initialised = false

const init = () => {
  if (initialised || typeof window === 'undefined' || !window.matchMedia) return
  initialised = true
  const mobileMq = window.matchMedia(`(max-width: ${MOBILE_MAX}px)`)
  const tabletMq = window.matchMedia(`(min-width: ${MOBILE_MAX + 1}px) and (max-width: ${TABLET_MAX}px)`)
  const sync = () => {
    isMobile.value = mobileMq.matches
    isTablet.value = tabletMq.matches
    // A drawer left open must not linger once we leave mobile width
    if (!isMobile.value) drawerOpen.value = false
  }
  sync()
  mobileMq.addEventListener('change', sync)
  tabletMq.addEventListener('change', sync)
}

export function useSidebar() {
  init()

  // Explicit user choice wins; otherwise default to icons-only on tablets.
  // The drawer on mobile always shows full labels.
  const collapsed = computed(() => {
    if (isMobile.value) return false
    return userPref.value !== null ? userPref.value : isTablet.value
  })

  const toggleCollapsed = () => {
    userPref.value = !collapsed.value
    writePref(userPref.value)
  }
  const openDrawer = () => { drawerOpen.value = true }
  const closeDrawer = () => { drawerOpen.value = false }
  const toggleDrawer = () => { drawerOpen.value = !drawerOpen.value }

  return { collapsed, isMobile, drawerOpen, toggleCollapsed, openDrawer, closeDrawer, toggleDrawer }
}
