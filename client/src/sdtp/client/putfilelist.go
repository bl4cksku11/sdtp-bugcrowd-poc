package client

import (
	"bytes"
	"encoding/json"
)

//----------------------------------------------------------------------
// Send a filelist to the server
//----------------------------------------------------------------------
func (connection Connection) PutFileList(filelist *FileList) (error, int) {
	buf, err := json.Marshal(filelist)
	if err != nil {
		return err, -1
	}

	return connection.PUT(fileURL, bytes.NewBuffer(buf))
}
