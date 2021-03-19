package main

import (
	"crypto/md5"
	"crypto/sha256"
	"encoding/hex"
	"hash"
	"io"
	"io/ioutil"
	"log"
	"os"
	"path"

	"gitlab.modaps.eosdis.nasa.gov/infrastructure/APS/containers/sdtp/client/src/sdtp/client"
)

//----------------------------------------------------------------------
// compute hash for a specified file, based on type from config.checksum
//----------------------------------------------------------------------
func checksum(path string) string {
	var hash hash.Hash

	switch config.Checksum {
		case "md5":
			hash = md5.New()
		case "sha256":
			hash = sha256.New()
	}

	file, err := os.Open(path)
	if err != nil {
		log.Fatal("Error: ", err)
	}

	defer file.Close()

	if _, err = io.Copy(hash, file); err != nil {
		log.Fatal("Error: ", err)
	}

	return config.Checksum + ":" + hex.EncodeToString(hash.Sum(nil))
}

//----------------------------------------------------------------------
// Take a list of filenames (paths) and return a FileList with
// all the files size/hash.  If a directory is specified, walk the
// directory tree and add all the files within the directory too.
//----------------------------------------------------------------------
func buildFilelist(filenames []string) *client.FileList {
	var files []client.File
	var filelist *client.FileList = new(client.FileList)
	files = treewalk(filenames, files)
	filelist.Files = files
	return filelist
}

func treewalk(filenames []string, files []client.File) []client.File {
	for _, filepath := range filenames {
		st, err := os.Stat(filepath)
		if err != nil {
			log.Print(err)
			continue
		}
		if st.IsDir() {
			filedir, err := ioutil.ReadDir(filepath)
			if err != nil {
				log.Fatal(err)
			}
			var morefiles []string
			for _, fileinfo := range filedir {
				if fileinfo.Name()[0] == '.' { // Skip dotfiles
					continue
				}
				morefiles = append(morefiles,
					path.Join(filepath, fileinfo.Name()))
			}
			if len(morefiles) > 0 {
				files = treewalk(morefiles, files)
			}
		} else {
			if config.Verbose {
				log.Printf("Adding %s", filepath)
			}
			filename := path.Base(filepath)
			files = append(files,
				client.File{Path: filepath,
					Name:     filename,
					Size:     st.Size(),
					Checksum: checksum(filepath),
					Location: config.Location + filename,
					Tags:     config.Tags})
		}
	}
	return files
}
