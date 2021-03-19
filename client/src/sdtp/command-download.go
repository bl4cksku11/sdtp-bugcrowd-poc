package main

import (
	"fmt"
	"os"
	"gitlab.modaps.eosdis.nasa.gov/infrastructure/APS/containers/sdtp/client/src/sdtp/client"
	"sync"
	"time"
)

var (
	failures sync.Map       // filename -> date last attempted
	errorFiles sync.Map     // filename -> file ID
)

// Every failed retrieve inserts the filename -> date last attempted
// into failures.  When trying a new file, this function checks to
// see if the file is in failures.  If not, return true
// If the file has previously failed, see if time is later than
// retrytime, then remove the file and return true, otherwise
// return false to skip the file for now.

func retry(filename string, id int64) bool {
	lastID, ok := errorFiles.Load(filename)
	if ok {
		if lastID != id {
			errorFiles.Delete(filename)
			return true
		}

		return false
	}

	lastTried, ok := failures.Load(filename)
	if ok {
		if time.Now().After(lastTried.(time.Time).Add(config.Retry)) {
			if config.Verbose {
				fmt.Printf("Retry downloading file '%s'\n", filename)
			}

			failures.Delete(filename)
			return true
		} else {
			return false
		}
	}
	return true
}

var waitgroup sync.WaitGroup

func worker(fileChan <-chan client.File) {
	defer waitgroup.Done()

	sdtp := SDTP()

	for file := range fileChan {
		if file.OK() {
			for i := 0; i < 2; i++ {
				if config.Verbose {
					fmt.Printf("Retrieving file '%s'...\n", file.Name)
				}

				err := sdtp.GetFile(file, config.Directory)
				if err == nil {
					if config.Verbose {
						fmt.Printf("Retrieved file '%s'\n", file.Name)
					}

					break
				} else {
					fmt.Printf("Error retrieving file '%s': %s\n", file, err)

					if i == 1 {
						failures.Store(file.Name, time.Now())
					}
				}

				time.Sleep(2000000000) // 2 seconds
			}
		} else {
			fmt.Printf("Error: Invalid file '%s' in listing from server\n", file.Name)
			errorFiles.Store(file.Name, file.Fileid)
		}
	}
}

const downloadUsage string = `Where each flag is one of the following options:

  --directory dirname
    Sets the name of the local directory to download files into.

  --poll interval
    Sets the amount of time to wait between calls to the server to ask for more
    files.

  --retry interval
    Sets the amount of time to wait between attempts to download the same file
    if it fails.

  --workers number
    Sets the maximum number of parallel downloads that will occur.

Intervals in the flags may be expressed in terms of hours, minutes, and seconds
as shown in this example interval, which sets the interval to 1 hour 20 minutes
30 seconds: 1h20m30s

This command will download any files from the server that this account has
subscribed to that have not yet been downloaded. Command line options override
any defaults specified in the configuration file as long as the values are
valid.

The account used may have any role.`

func downloadHelp(interface{}, []string) error {
	fmt.Printf("Usage: %s download [flags]\n\n", os.Args[0])
	fmt.Printf("%s\n", downloadUsage)
	return nil
}

func downloadCommand(downloadFlags interface{}, args []string) error {
	sdtp := SDTP()
	tags := args

	// Parse any command line arguments.
	flags := downloadFlags.(*DownloadFlags)

	if *flags.Workers != ^uint(0) {
		config.Workers = *flags.Workers
	}

	if *flags.Poll >= 0 {
		config.Poll = *flags.Poll
	}

	if *flags.Retry > 0 {
		config.Retry = *flags.Retry
	}

	if *flags.Directory != "" {
		config.Directory = *flags.Directory
	}

	for {
		numFiles := 0
		if config.Verbose {
			fmt.Printf("Getting file list from server...\n")
		}

		filelist, err := sdtp.GetFileList(tags)
		if err != nil {
			return fmt.Errorf("Error getting file list from server: ", err)
		} else if config.Dryrun {
			fmt.Printf("Retrieved file list from server:\n")
			filelist.Print()
		} else {
			if config.Verbose {
				fmt.Printf("Retrieved file list from server:\n")
				filelist.Print()
			}

			fileChan := make(chan client.File)

			for i := uint(0); i < config.Workers; i++ {
				waitgroup.Add(1)
				go worker(fileChan)
			}

			for _, file := range filelist.Files {
				if retry(file.Name, file.Fileid) {
					fileChan <- file
					numFiles++
				}
			}

			close(fileChan)
			waitgroup.Wait()
		}

		// Are we supposed to poll? If not, bail now. If so, sleep until the
		// next polling timeout.
		if config.Poll == 0 || config.Dryrun {
			return nil
		} else {
			time.Sleep(config.Poll)
		}
	}

	return nil
}
