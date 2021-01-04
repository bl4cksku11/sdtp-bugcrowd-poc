package main

import (
	"fmt"
	"github.com/fsnotify/fsnotify"
	"os"
	"path"
	"strings"
)

const monitorUsage string = `Where each dirname is a single directory to monitor for new files to add to the
server and each flag is one of the following options:

  --checksum sha256|md5
    Sets the checksum used on the file to use the specified algorithm.

  --location prefix
    Sets the prefix where subscribers can download the file from. This should
    generally be a https or http URL, without the filename portion (the filename
    will be added automatically).

  --tags key=value[,key=value[,...]]
    Sets tags and their values for the file. Each entry must be separated by a
    comma.

This command will monitor each of the specified directories for new files and
automatically add them to the SDTP server when found. Please note that the files
will be added immediately after the file is created in the directory, so
generally this command should only be used if you are moving files into the
directory, rather than creating them on the fly in the directory. The flags
specified, if any, will override the defaults for the checksum algorithm,
location prefix, and tags that are set in the configuration file.

This command requires the provider or admin role on the server.`

func monitorHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s monitor [flags] dirname [dirname ...]\n\n", os.Args[0])
	fmt.Printf("%s\n", monitorUsage)
	return nil
}

//----------------------------------------------------------------------
// Take a command line directory and monitor it for any new files.
// Send them to the server as a filelist.  Does not transfer the
// content of the files, just the metadata.
//----------------------------------------------------------------------
func monitorCommand(flags interface{}, args []string) error {
	uploadFlags := flags.(*UploadFlags)

	// Override config options with those provided on the command line
	if *uploadFlags.Checksum != "" {
		config.Checksum = *uploadFlags.Checksum
	}

	if *uploadFlags.Location != "" {
		config.Location = *uploadFlags.Location
	}

	if *uploadFlags.Tags != "" {
		config.Tags = make(map[string]interface{})
		for _, tag := range strings.Split(*uploadFlags.Tags, ",") {
			parts := strings.Split(tag, "=")
			if len(parts) != 2 {
				return fmt.Errorf("Tag must be a 'key=value' pair : ", tag)
			}

			config.Tags[parts[0]] = parts[1]
		}
	}

	if len(args) != 1 || args[0] == "" {
		return fmt.Errorf("Must supply directory")
	}

	directory := args[0]

	if config.Verbose {
		fmt.Printf("Monitor directory '%s'\n", directory)
	}

	watcher, err := fsnotify.NewWatcher()
	if err != nil {
		return fmt.Errorf("Error watching directory '%s': %s", directory, err)
	}

	defer watcher.Close()
	errchan := make(chan error)
	go func(errchan chan<- error) {
		for {
			select {
			case event, ok := <-watcher.Events:
				if !ok {
					errchan <- nil
					return
				}

				if (event.Op & fsnotify.Create) != fsnotify.Create ||
					path.Base(event.Name)[0] == '.' {
					continue
				}

				filelist := buildFilelist([]string{event.Name})
				if len(filelist.Files) > 0 {
					if config.Dryrun {
						fmt.Printf("New file(s):\n")
						filelist.Print()
						continue
					}

					sdtp := SDTP()
					err, _ := sdtp.PutFileList(filelist)
					if err == nil && config.Verbose {
						fmt.Printf("Uploaded file '%s'\n", event.Name)
					}

					if err != nil {
						errchan <- fmt.Errorf("Error uploading file '%s': %s", event.Name, err)
						return
					}
				}

			case err, ok := <-watcher.Errors:
				if !ok {
					errchan <- fmt.Errorf("Watcher returned non-ok status in error poll: %s", err)
					return
				}

				errchan <- fmt.Errorf("Error watching directory: %s", err)
				return
			}
		}
	}(errchan)

	err = watcher.Add(directory)
	if err != nil {
		close(errchan)
		return fmt.Errorf("Error adding dirctory '%s' to watcher: %s", directory, err)
	}

	err = <- errchan
	if(err != nil) {
		close(errchan)
		return err
	}

	return nil
}
