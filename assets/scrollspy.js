/*
 * Side menu highlighting. Marks the menu link for the section currently in the
 * middle of the screen. Dash renders the page after this script loads, so it
 * waits until the sections exist before it starts watching them.
 */
(function () {
  function start() {
    var links = Array.prototype.slice.call(document.querySelectorAll(".rail__link"));
    var sections = links
      .map(function (link) { return document.getElementById(link.dataset.target); })
      .filter(Boolean);
    if (!links.length || sections.length !== links.length) {
      return false;
    }

    function mark(id) {
      links.forEach(function (link) {
        var current = link.dataset.target === id;
        link.classList.toggle("is-current", current);
        if (current) {
          link.setAttribute("aria-current", "location");
        } else {
          link.removeAttribute("aria-current");
        }
      });
    }

    // A section counts as current when it crosses a thin band just above the middle.
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          mark(entry.target.id);
        }
      });
    }, { rootMargin: "-35% 0px -60% 0px" });

    sections.forEach(function (section) { observer.observe(section); });
    return true;
  }

  var tries = 0;
  var timer = setInterval(function () {
    tries += 1;
    if (start() || tries > 100) {
      clearInterval(timer);
    }
  }, 100);
})();
