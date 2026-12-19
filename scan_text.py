from tokens import Token, LexError


def scan_string(src, pos, line, col):
   
    start_pos = pos #save the starting position of the string
    start_col = col
    quote = src[pos] #get the quote character ""

    pos += 1 #bnskip the opening quote ashan ndkhol aal gwa el string ala tol
    col += 1

    while pos < len(src):
        ch = src[pos] #get the current character in the string

        if ch == quote:
            pos += 1
            col += 1
            lexeme = src[start_pos:pos] #get the lexeme of the string from the starting position to the current position
            return Token("STRING", lexeme, line, start_col), None, pos, line, col #create a token for the string and return it

        if ch == "\n": #check for new line in the string if yes return an error and skip the string
            break

        if ch == "\\" and pos + 1 < len(src) and src[pos + 1] != "\n": #
            #one line comment
            #check for escape character if yes skip it and the next character
            #if the item in backslash w fe baadeh item hanskip el backslash w ndkho. aal baadeh
            pos += 2
            col += 2
            continue

        pos += 1
        col += 1

   
    error = LexError("unclosed string literal starting", line, start_col) #law el loop khelst mn gher ma ykon feh qoutation mark
    return None, error, pos, line, col  #no token to return, just return the error and the new position and column


def skip_comment(src, pos, line, col):
   #save the staring location 
    start_line = line
    start_col = col

    
    if src.startswith("//", pos): #law el string bad2 b // yebaa hwa comment and we need to skip it
        while pos < len(src) and src[pos] != "\n":
            pos += 1  #b n skip el comment
            col += 1
        
        return None, None, pos, line, col #no token or error to return, just skip the comment and return the new position and column

    pos += 2 #skip 2 opening characters of the comment //
    col += 2 #skip 2 opening characters of the comment /*

    while pos < len(src): #loop through the characters in the comment until we reach the end of the comment or the end of the source code
        if src.startswith("*/", pos):
            pos += 2
            col += 2
            return None, None, pos, line, col

        if src[pos] == "\n": #check for new line in the comment if yes update the line and column
            line += 1
            col = 1
        else: #if the character is not a new line, increment the column
            col += 1
        pos += 1

  
    error = LexError("unclosed comment starting", start_line, start_col)
    return None, error, pos, line, col