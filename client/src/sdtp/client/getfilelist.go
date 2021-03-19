package client

import (
	"encoding/json"
	"fmt"
	"io/ioutil"
	"net/url"
	"strings"
)

// Take a slice of strings like 'tag=value' and turn into a URL
// encoded parameter list
func parseTags(args []string) (string, error) {
	tags := url.Values{}
	for _, tag := range args {
		parts := strings.Split(tag, "=")
		if len(parts) != 2 {
			return "", fmt.Errorf("Specify tag=value (%s)", tag)
		}
		tags.Add(parts[0], parts[1])
	}
	return tags.Encode(), nil
}

//----------------------------------------------------------------------
// Get filelist, filtering with a list of tags
//----------------------------------------------------------------------
func (connection Connection) GetFileList(tags []string) (*FileList, error) {
	var filelist *FileList = new(FileList)
	URL := fileURL

	tagstr, err := parseTags(tags)
	if err != nil {
		return nil, err
	}

	if tagstr != "" {
		URL += "?" + tagstr
	}

	body, err, status := connection.GET(URL)
	if err != nil {
		if status == 404 {
			err = nil
		}

		return nil, err
	}

	data, err := ioutil.ReadAll(body)
	if err != nil {
		return nil, err
	}

	err = json.Unmarshal(data, &filelist.Files)
	return filelist, err
}
