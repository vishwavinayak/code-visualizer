// Open the panel when the user clicks the toolbar icon.
// Chrome shows it in the side panel; Firefox and Zen show it in the sidebar.

function openPanelOnActionClick() {
  chrome.sidePanel.setPanelBehavior({ openPanelOnActionClick: true }).catch(() => {});
}

if (chrome.sidePanel?.setPanelBehavior) {
  chrome.runtime.onInstalled.addListener(openPanelOnActionClick);
  chrome.runtime.onStartup.addListener(openPanelOnActionClick);
} else if (globalThis.browser?.sidebarAction) {
  // toggle() must run inside the click handler itself, so no await before it.
  browser.action.onClicked.addListener(() => {
    browser.sidebarAction.toggle();
  });
}
