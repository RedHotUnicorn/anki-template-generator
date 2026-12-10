window.customActions = window.customActions || {};
window.customActions.replayWord = function () {
  var audio = document.querySelector(".gw-word-audio");
  if (audio && typeof audio.play === "function") {
    audio.play();
    return;
  }

  var replayButton = document.querySelector(".replay-button");
  if (replayButton && typeof replayButton.click === "function") {
    replayButton.click();
  }
};
