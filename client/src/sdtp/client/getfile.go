package client

import (
	"crypto/md5"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"hash"
	"io"
	"os"
	"path"
	"strings"
)

//----------------------------------------------------------------------
// From "md5:98475036dc73d318982805bf4b16e8b2"
// Create a Hash computing object and split off the hash string
//----------------------------------------------------------------------
func getHash(checksum string) (hash.Hash, string, error) {
	parts := strings.Split(checksum, ":")

	if len(parts) != 2 {
		return nil, "", fmt.Errorf("Bad Checksum %", checksum)
	}

	switch parts[0] {
	case "md5":
		return md5.New(), parts[1], nil
	case "sha256":
		return sha256.New(), parts[1], nil
	default:
		return nil, "", fmt.Errorf("Unknown checksum type %s", parts[1])
	}
}

//----------------------------------------------------------------------
// Get a single file, verify size/hash, then acknowledge
//----------------------------------------------------------------------
func (connection Connection) GetFile(file File, dir string) error {
	hash, checksum, err := getHash(file.Checksum)
	if err != nil {
		return err
	}

	URL := fmt.Sprintf("%s/%d", fileURL, file.Fileid)

	body, err, _ := connection.GET(URL)
	if err != nil {
		return err
	}

	defer body.Close()

	tmpfile := path.Join(dir, fmt.Sprintf(".tmp.%d", file.Fileid))
	realfile := path.Join(dir, file.Name)

	out, err := os.Create(tmpfile)
	if err != nil {
		return fmt.Errorf("Failed to write to %s", dir)
	}

	defer os.Remove(tmpfile)

	// Tee file to both hash computation and output file
	filesize, err := io.Copy(out, io.TeeReader(body, hash))

	out.Close()

	if err != nil {
		return err
	}

	if filesize != file.Size {
		return fmt.Errorf("File size incorrect for %d (%s) %d/%d",
			file.Fileid, file.Name, filesize, file.Size)
	}

	if checksum != hex.EncodeToString(hash.Sum(nil)) {
		return fmt.Errorf("Checksum verification failed for %d (%s)",
			file.Fileid, file.Name)
	}

	if err = os.Rename(tmpfile, realfile); err != nil {
		return err
	}

	// Delete our subscription to this file.
	err, _ = connection.DELETE(URL)
	return err
}
