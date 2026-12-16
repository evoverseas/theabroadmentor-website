(function () {
var d = document, w = window;
var fd = d.querySelector(".finder");
if (fd) {
var data = JSON.parse(fd.getAttribute("data-f")), out = fd.querySelector(".finder-out");
var base = out.getAttribute("href").replace(/[^\/]*$/, ""); /* keeps working under a preview sub-path */
var pick = function () {
var g = fd.querySelector("[name=goal]:checked"), c = fd.querySelector("select").value;
var s = data.r[(g ? g.value : "cost") + "|" + c] || data.r[(g ? g.value : "cost") + "|"];
if (!s) return;
out.href = base + s + ".html";
out.querySelector("b").textContent = data.t[s];
out.classList.remove("flash"); void out.offsetWidth; out.classList.add("flash");
};
fd.addEventListener("change", pick);
fd.addEventListener("submit", function (e) { e.preventDefault(); location.href = out.href; });
}
})();
