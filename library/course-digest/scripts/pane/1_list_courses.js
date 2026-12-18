// Run in the signed-in Skool tab (Browser pane javascript_tool) while on /<community>/classroom.
// Lists every course with its lock state. Proves the login works before you scrape anything.
//   metadata.privacy: 0 = open, 1 = needs a paid membership tier, 2 = access-restricted (level/drip lock).
// A page that redirects to /about with a LOG IN button means the pane is not signed in: ask the user to
// log in inside the pane (a login in their normal Chrome does not carry over) and try again.
const d0 = JSON.parse(document.getElementById('__NEXT_DATA__').textContent).props.pageProps;
if (!d0.allCourses) throw new Error('no classroom data on this page: not signed in, or not on /classroom');
({
  url: location.href,
  courses: d0.allCourses.map(c => ({
    id: c.id, name: c.name, title: c.metadata.title, lock: c.metadata.privacy, modules: c.metadata.numModules,
  })),
})
