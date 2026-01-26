// frontend/src/static/js/components/playlist-page/PlaylistSharing.jsx
import React, { useState } from 'react';
import { PlaylistPageActions } from '../../utils/actions/';
import { CircleIconButton, MaterialIcon } from '../_shared/';
import PlaylistShareModal from './PlaylistShareModal';

export function PlaylistSharing({ readers, editors, playlistId, loggedinUserPlaylist }) {
    const [showModal, setShowModal] = useState(false);

    if (!loggedinUserPlaylist) return null;

    return (
        <div className="playlist-sharing">
            <h3>Sharing</h3>

            <div className="sharing-section">
                <label>Read-only users:</label>
                <UserList
                    users={readers}
                    playlistId={playlistId}
                    mode="reader"
                />
                <button className="add-user-btn" onClick={() => setShowModal('reader')}>
                    + Add user
                </button>
            </div>

            <div className="sharing-section">
                <label>Read–write users:</label>
                <UserList
                    users={editors}
                    playlistId={playlistId}
                    mode="editor"
                />
                <button className="add-user-btn" onClick={() => setShowModal('editor')}>
                    + Add user
                </button>
            </div>

            {showModal && (
                <PlaylistShareModal
                    playlistId={playlistId}
                    mode={showModal}
                    onClose={() => setShowModal(false)}
                />
            )}
        </div>
    );
}

function UserList({ users, playlistId, mode }) {
    return (
        <div className="user-pill-container">
            {(!users || users.length === 0) && <span className="none">None</span>}
            {users && users.map((user) => (
                <div className="user-pill" key={user}>
                    {user}
                    <span
                        className="remove-pill"
                        onClick={() => PlaylistPageActions.removeSharedUser(playlistId, user, mode)}
                    >
                        ×
                    </span>
                </div>
            ))}
        </div>
    );
}

