-- Input must be the backend's unique private copy, never a user's open file.
-- Terms verified against the installed Word 16.114.3 scripting dictionary:
-- open(read only/add to recent files), posix full name, save as(format PDF),
-- and CocoaStandard close(saving no). No application-wide preferences change.
on run argv
	if (count of argv) is not 2 then error "Expected private DOCX path and new PDF path"
	set inputPath to item 1 of argv
	set outputPath to item 2 of argv
	set ownedDocument to missing value
	with timeout of 180 seconds
		tell application "Microsoft Word"
			-- Refuse to take ownership of any already-open document.
			repeat with candidate in documents
				if (posix full name of candidate) is inputPath then error "Private export input is already open; refusing to use or close it"
			end repeat
			try
				open (POSIX file inputPath) read only true add to recent files false
				-- Match the unique path, not selection, focus, or document index.
				repeat with candidate in documents
					if (posix full name of candidate) is inputPath then
						set ownedDocument to contents of candidate
						exit repeat
					end if
				end repeat
				if ownedDocument is missing value then error "Word did not return the private export document"
				save as ownedDocument file name outputPath file format format PDF add to recent files false
				close ownedDocument saving no
				set ownedDocument to missing value
			on error errorMessage number errorNumber
				if ownedDocument is not missing value then
					try
						close ownedDocument saving no
					on error cleanupMessage number cleanupNumber
						error (errorMessage & "; private-document close failed: " & cleanupMessage) number errorNumber
					end try
				end if
				error errorMessage number errorNumber
			end try
		end tell
	end timeout
	return "exported; private document closed without saving"
end run
