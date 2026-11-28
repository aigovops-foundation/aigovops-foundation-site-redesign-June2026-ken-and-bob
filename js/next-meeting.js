// Formats the next community meeting for the "Next meeting" lines.
// Pacific time always; the viewer's own day and hour beside it when they are elsewhere,
// because a 2 PM Thursday meeting is Friday morning in Singapore.
(function (root) {
  var PACIFIC = 'America/Los_Angeles';
  var OPTS = { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short' };

  function fmt(t, zone) {
    return new Intl.DateTimeFormat('en-US', Object.assign({ timeZone: zone }, OPTS)).format(t);
  }

  function viewerZone() {
    try { return Intl.DateTimeFormat().resolvedOptions().timeZone || ''; } catch (e) { return ''; }
  }

  function when(t, zone) {
    var pacific = fmt(t, PACIFIC);
    zone = zone === undefined ? viewerZone() : zone;
    var local = '';
    if (zone) { try { local = fmt(t, zone); } catch (e) { local = ''; } }
    if (local === pacific) return pacific;
    return pacific + ' · ' + (local ? local + ' your time' : fmt(t, 'UTC'));
  }

  var api = { when: when, PACIFIC: PACIFIC };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.AiGovOpsNextMeeting = api;
})(this);
