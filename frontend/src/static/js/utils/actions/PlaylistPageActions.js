// src/static/js/utils/actions/PlaylistPageActions.js

import Dispatcher from '../dispatcher.js';

// --- local helpers for CSRF + PUT -------------------------------------

function getCookie(name) {
  let cookieValue = null;

  if (document.cookie && document.cookie !== '') {
    const cookies = document.cookie.split(';');
    for (let i = 0; i < cookies.length; i += 1) {
      const cookie = cookies[i].trim();
      if (cookie.substring(0, name.length + 1) === `${name}=`) {
        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
        break;
      }
    }
  }

  return cookieValue;
}

function putJson(url, data) {
  const csrftoken = getCookie('csrftoken'); // Django default cookie name
  const headers = {
    'Content-Type': 'application/json',
  };

  if (csrftoken) {
    headers['X-CSRFToken'] = csrftoken;
  }

  return fetch(url, {
    method: 'PUT',
    credentials: 'same-origin',
    headers,
    body: JSON.stringify(data || {}),
  }).then((response) => {
    if (!response.ok) {
      // Try to parse JSON error body, but don't crash if it's not JSON
      return response
        .json()
        .catch(() => ({}))
        .then((body) => {
          const err = new Error('Request failed');
          err.status = response.status;
          err.body = body;
          throw err;
        });
    }
    // 204 NO CONTENT etc. – try JSON, fall back to empty object
    return response.json().catch(() => ({}));
  });
}

// --- existing playlist actions ----------------------------------------

export function loadPlaylistData() {
  Dispatcher.dispatch({
    type: 'LOAD_PLAYLIST_DATA',
  });
}

export function toggleSave() {
  Dispatcher.dispatch({
    type: 'TOGGLE_SAVE',
  });
}

export function updatePlaylist(playlist_data) {
  Dispatcher.dispatch({
    type: 'UPDATE_PLAYLIST',
    playlist_data,
  });
}

export function removePlaylist() {
  Dispatcher.dispatch({
    type: 'REMOVE_PLAYLIST',
  });
}

export function removedMediaFromPlaylist(media_id, playlist_id) {
  Dispatcher.dispatch({
    type: 'MEDIA_REMOVED_FROM_PLAYLIST',
    media_id,
    playlist_id,
  });
}

export function reorderedMediaInPlaylist(newMediaData) {
  Dispatcher.dispatch({
    type: 'PLAYLIST_MEDIA_REORDERED',
    playlist_media: newMediaData,
  });
}

// --- NEW: sharing actions ---------------------------------------------

export function addSharedUser(playlistId, username, mode) {
  // mode: "reader" | "editor"
  return putJson(`/api/v1/playlists/${playlistId}/share/`, {
    user: username,
    mode,
  })
    .then(() => {
      Dispatcher.dispatch({
        type: 'PLAYLIST_SHARING_UPDATED',
      });
    })
    .catch((error) => {
      console.error('Failed to share playlist', error);
      Dispatcher.dispatch({
        type: 'PLAYLIST_SHARING_UPDATE_FAILED',
      });
    });
}

export function removeSharedUser(playlistId, username, mode) {
  return putJson(`/api/v1/playlists/${playlistId}/unshare/`, {
    user: username,
    mode,
  })
    .then(() => {
      Dispatcher.dispatch({
        type: 'PLAYLIST_SHARING_UPDATED',
      });
    })
    .catch((error) => {
      console.error('Failed to unshare playlist', error);
      Dispatcher.dispatch({
        type: 'PLAYLIST_SHARING_UPDATE_FAILED',
      });
    });
}

