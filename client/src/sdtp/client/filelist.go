package client

import (
	"fmt"
	"gopkg.in/yaml.v3"
	"io/ioutil"
	"log"
)

type File struct {
	Path     string                 `json:"-" yaml:"-"`
	Fileid   int64                  `json:"fileid,omitempty" yaml:"-"`
	Name     string                 `json:"name" yaml:"name,omitempty"`
	Checksum string                 `json:"checksum"`
	Size     int64                  `json:"size"`
	Location string                 `json:"location" yaml:"location,omitempty"`
	Expires  uint64                 `json:"expires,omitempty" yaml:"expires,omitempty"`
	Tags     map[string]interface{} `json:"tags,omitempty" yaml:"tags,omitempty"`
}

type FileList struct {
	Files []File `json:"files"`
}

// Is a file reasonable?
func (file File) OK() bool {
	return file.Fileid != 0 &&
		file.Name != "" &&
		file.Size != 0 &&
		file.Checksum != ""
}

//----------------------------------------------------------------------
// Print a filelist as YAML
//----------------------------------------------------------------------
func (flist FileList) Print() {
	buf, err := yaml.Marshal(flist.Files)
	if err != nil {
		log.Fatal("Error: ", err)
	}
	fmt.Print(string(buf))
}

//----------------------------------------------------------------------
// Parse filelist as YAML from a disk file
//----------------------------------------------------------------------
func ParseYAML(filename string) (*FileList, error) {
	var flist []File
	var filelist *FileList = new(FileList)

	buf, err := ioutil.ReadFile(filename)
	if err != nil {
		return nil, fmt.Errorf("Cannot read file '%s': %s", filename, err)
	}

	err = yaml.Unmarshal(buf, &flist)
	if err != nil {
		return nil, fmt.Errorf("YAML Parse Error: %s", err)
	}

	filelist.Files = flist
	return filelist, nil
}
