window.customActions = window.customActions || {};
window.customActions.replayWord = function () {
  var api = window.AnkiTemplate;
  return api && typeof api.dispatchAction === "function"
    ? api.dispatchAction("audio.replay")
    : false;
};
