
(function () {
  window.AnkiTemplate = window.AnkiTemplate || {};
  var bindings = window.AnkiTemplate._bindings;
  if (!bindings) {
    bindings = new WeakMap();
    window.AnkiTemplate._bindings = bindings;
  }
  window.AnkiTemplate.bindOnce = function (element, eventName, key, handler, options) {
    if (!element || typeof handler !== "function") return;
    var elementBindings = bindings.get(element);
    if (!elementBindings) {
      elementBindings = new Set();
      bindings.set(element, elementBindings);
    }
    var bindingKey = eventName + ":" + key;
    if (elementBindings.has(bindingKey)) return;
    elementBindings.add(bindingKey);
    element.addEventListener(eventName, handler, options);
  };
})();
