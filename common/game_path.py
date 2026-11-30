from pathlib import Path

class GamePath(Path):
    """The game folder of a Paradox game (e.g. .../Europa Universalis V/game), which is used as the
    base_folder of the parser.

    Some games have content in more than one place. For example eu5 has additional files in
    game/dlc/<dlc folder>/ which use the same folder structure as the base game. The methods of
    this class search all these places, so the calling code doesn't need to know about them.

    Subclasses only need to override content_folders() to add these extra folders.

    The new methods should only be called on the game folder itself. Paths which are created from
    it (e.g. with / or glob) are also GamePath objects, but they don't know where the game folder is.
    """

    def content_folders(self) -> list[Path]:
        """The folders which contain game content, each with the same folder structure (in_game,
        main_menu, ...).

        The default is just the game folder itself. Subclasses override this to add folders like DLCs.
        """
        return [self]

    def glob_including_dlc(self, pattern: str) -> list[Path]:
        """Like Path.glob(), but searches all content folders instead of only the game folder.

        Args:
            pattern: a glob pattern relative to a content folder, e.g. 'in_game/events/**/*.txt'

        Returns:
            the matching files from all content folders. The order is not guaranteed, so sort the
            result if the order matters
        """
        content_folders = self.content_folders()
        results: list[Path] = []
        for folder in content_folders:
            results.extend(folder.glob(pattern))

        return results

    def split_dlc_path(self, path: Path) -> tuple[str | None, Path]:
        """Split a file path into the DLC folder it belongs to and the path inside that folder.

        e.g. game/dlc/D009_across_the_pillars/in_game/events/a.txt => ('D009_across_the_pillars', Path('in_game/events/a.txt'))
             game/in_game/events/a.txt => (None, Path('in_game/events/a.txt'))

        Args:
            path: a file inside the game folder, e.g. one which was returned by glob_including_dlc()

        Returns:
            a tuple of the name of the DLC folder (None for files from the base game) and the path
            relative to that DLC folder or the game folder

        Raises:
            ValueError: if the path is not inside the game folder
        """
        for folder in self.content_folders():
            if folder == self:
                continue

            if path.is_relative_to(folder):
                return folder.name, path.relative_to(folder)

        return None, path.relative_to(self)
    
    
