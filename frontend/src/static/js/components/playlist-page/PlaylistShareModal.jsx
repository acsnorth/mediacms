import React, { useState } from 'react';
import { PlaylistPageActions } from '../../utils/actions/';
import { PopupMain, CircleIconButton, MaterialIcon } from '../_shared/';

export default function PlaylistShareModal({ playlistId, mode, onClose }) {
    const [username, setUsername] = useState('');

    function onShare() {
        PlaylistPageActions.addSharedUser(playlistId, username, mode);
        onClose();
    }

    return (
        <div className="popup-fullscreen">
            <PopupMain>
                <div className="edit-playlist-form-wrap">
                    <div className="edit-playlist-popup-title">
                        Share playlist
                        <CircleIconButton type="button" onClick={onClose}>
                            <MaterialIcon type="close" />
                        </CircleIconButton>
                    </div>

                    <label>Username:</label>
                    <input
                        type="text"
                        className="form-control"
                        value={username}
                        onChange={(e) => setUsername(e.target.value)}
                    />

                    <div className="modal-actions">
                        <button className="button-link" onClick={onClose}>Cancel</button>
                        <button className="button-link" onClick={onShare}>Share</button>
                    </div>
                </div>
            </PopupMain>
        </div>
    );
}

