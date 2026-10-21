const yearElement = document.getElementById("current-year");

if (yearElement) {
  yearElement.textContent = new Date().getFullYear();
}

const currentPath = window.location.pathname;
const navigationLinks = document.querySelectorAll(".site-nav__link");

navigationLinks.forEach((link) => {
  const linkPath = new URL(link.href).pathname;
  const isHome = linkPath === "/" && currentPath === "/";
  const isSection = linkPath !== "/" && currentPath.startsWith(linkPath);

  if (isHome || isSection) {
    link.setAttribute("aria-current", "page");
  }
});
